from Utility_Functions.config.constants import PURCHASE_LINE_TABLE, PURCHASE_HSN_GST_TABLE, PURCHASE_COMMENTS_TABLE, GST_CODE_TABLE, PURCHASE_EMAIL_TABLE, PURCHASE_HEADER_MAIN, PURCHASE_HEADER_STATE, PURCHASE_HEADER_GST, APPROVAL_ENTRY_TABLE, PAYMENT_TERMS_CODE_TABLE, SHIPMENT_METHOD_TABLE, TRANSACTION_SPECIFICATION_TABLE, ITEM_MASTER_TABLE, SPECIFICATION_CODE_TABLE
from Utility_Functions.config.database import execute_update_with_retry, get_odbc_connection_string, get_table_schema, row_to_dict, get_state_info, get_engine
import pyodbc
import uuid
from datetime import datetime
from sqlalchemy import text
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
import json
import re
import uuid
from Utility_Functions.config.secure import encrypt, decrypt
from Utility_Functions.config.utility_functions import format_utc_timestamp_as_ist, get_utc_timestamp, smtp_send_message
from Utility_Functions.config.warning_alerts import (
    MODULE_PURCHASE_ORDER,
    clear_missing_approver,
    clear_missing_creator,
    notify_missing_approver,
    notify_missing_creator,
    report_checker_exception,
    sweep_module_order_alerts,
)

# Purchase Header columns used by check_purchase_order_pending_emails (see purchase_main_table.txt)
_PURCHASE_HEADER_MAIN_COLUMNS = (
    "[Order Date]",
    "[Pay-to Vendor No_]",
    "[Buy-from Vendor Name]",
    "[Buy-from Address]",
    "[Buy-from Contact]",
    "[Buy-from Post Code]",
    "[Payment Terms Code]",
    "[Shipment Method Code]",
    "[Transaction Specification]",
    "[Assigned User ID]",
)
PURCHASE_HEADER_MAIN_SELECT = ", ".join(_PURCHASE_HEADER_MAIN_COLUMNS)


class PurchaseDatabaseQueryError(Exception):
    def __init__(self, table_name, original_error):
        self.table_name = table_name
        self.original_error = original_error
        super().__init__(str(original_error))


def _purchase_debug_enabled():
    debug_enabled = os.getenv("PURCHASE_ORDER_DEBUG", "false").strip().lower()
    return debug_enabled in {"1", "true", "yes", "on"}


def _purchase_debug_print(message):
    if _purchase_debug_enabled():
        print(message)


def _normalized_column_name(column_name):
    return re.sub(r"[^a-z0-9]", "", str(column_name or "").lower())


def _find_column(row, *candidate_names):
    if not row:
        return None
    normalized_candidates = {
        _normalized_column_name(candidate)
        for candidate in candidate_names
    }
    for column_name, value in row.items():
        if _normalized_column_name(column_name) in normalized_candidates:
            return value
    return None


def fetch_item_specifications(cursor, item_no):
    item_no = str(item_no or "").strip()
    if not item_no:
        return []

    cursor.execute(
        f"SELECT * FROM {ITEM_MASTER_TABLE} WHERE [No_] = ?",
        item_no,
    )
    item_row = cursor.fetchone()
    if not item_row:
        return []

    item_data = row_to_dict(cursor, item_row)
    qc_required = _find_column(item_data, "QC Required")
    if str(qc_required if qc_required is not None else "").strip() in {"", "0", "False", "false"}:
        return []

    specification_code = _find_column(
        item_data,
        "Item Specification Code",
        "Item Specifiction Code",
    )
    specification_code = str(specification_code or "").strip()
    if not specification_code:
        return []

    cursor.execute(f"SELECT TOP 0 * FROM {SPECIFICATION_CODE_TABLE}")
    specification_columns = {
        _normalized_column_name(column[0]): column[0]
        for column in cursor.description
    }
    code_column = (
        specification_columns.get(_normalized_column_name("Item Specification Code"))
        or specification_columns.get(_normalized_column_name("Item Specifiction Code"))
    )
    if not code_column:
        return []

    line_no_column = specification_columns.get(_normalized_column_name("Line No_"))
    order_by = f" ORDER BY [{line_no_column}] ASC" if line_no_column else ""
    cursor.execute(
        f"SELECT * FROM {SPECIFICATION_CODE_TABLE} WHERE [{code_column}] = ?{order_by}",
        specification_code,
    )

    specifications = []
    for specification_row in cursor.fetchall():
        specification_data = row_to_dict(cursor, specification_row)
        description = _find_column(specification_data, "Description")
        text_value = _find_column(specification_data, "Text Value")
        if str(description or "").strip() or str(text_value or "").strip():
            specifications.append({
                "Description": str(description or "").strip(),
                "Text Value": str(text_value or "").strip(),
            })
    return specifications


def _format_assigned_user_name(assigned_user_id):
    account_name = str(assigned_user_id or "").strip().rsplit("\\", 1)[-1]
    name_parts = [part for part in re.split(r"[._\s]+", account_name) if part]
    return " ".join(part.capitalize() for part in name_parts)


def fetch_purchase_line_items(no_):
    items_list = []
    current_table = PURCHASE_LINE_TABLE
    
    query_lines = f"""
        SELECT [Line No_], [No_], [Description], [Unit of Measure],
               [Direct Unit Cost], [Quantity], [Amount]
        FROM {PURCHASE_LINE_TABLE}
        WHERE [Document No_] = ?
        ORDER BY [Line No_] ASC
    """
    
    try:
        with pyodbc.connect(get_odbc_connection_string()) as conn:
            cursor = conn.cursor()
            _purchase_debug_print(f"Querying table {current_table} for Purchase No_: {no_}")
            cursor.execute(query_lines, (no_,))
            line_columns = [column[0] for column in cursor.description]
            line_items = cursor.fetchall()
            
            if line_items:
                print(f"Found {len(line_items)} line items for Purchase No_: {no_}")

                # Map every line before the cursor is reused for related lookups.
                items_list = [dict(zip(line_columns, line_row)) for line_row in line_items]
                specification_cache = {}
                for item_dict in items_list:
                    item_no = str(item_dict.get("No_") or "").strip()
                    if item_no not in specification_cache:
                        try:
                            specification_cache[item_no] = fetch_item_specifications(cursor, item_no)
                        except pyodbc.Error as e:
                            print(
                                f"Warning: Could not fetch specifications for item "
                                f"{item_no} on Purchase No_ {no_}: {e}"
                            )
                            specification_cache[item_no] = []
                    item_dict["Specifications"] = specification_cache[item_no]
                    
                    desc = item_dict.get('Description', 'N/A')
                    qty = item_dict.get('Quantity', 0)
                    unit = item_dict.get('Unit of Measure', '')
                    cost = item_dict.get('Direct Unit Cost', 0)
                    
                    print(f"  - {desc}: {qty} {unit} @ {cost}")

                query_hsn_codes = f"""
                    SELECT [Line No_], [HSN_SAC Code]
                    FROM {PURCHASE_HSN_GST_TABLE}
                    WHERE [Document No_] = ?
                    ORDER BY [Line No_] ASC
                """
                current_table = PURCHASE_HSN_GST_TABLE
                _purchase_debug_print(f"Querying table {current_table} for Purchase No_: {no_}")
                cursor.execute(query_hsn_codes, (no_,))
                hsn_codes = cursor.fetchall()
                hsn_by_line_no = {
                    hsn_row[0]: hsn_row[1]
                    for hsn_row in hsn_codes
                }
                if len(hsn_by_line_no) != len(items_list):
                    _purchase_debug_print(
                        f"WARNING: Found {len(hsn_by_line_no)} HSN codes for "
                        f"{len(items_list)} line items on Purchase No_: {no_}"
                    )
                for item_dict in items_list:
                    item_dict['HSN_SAC Code'] = hsn_by_line_no.get(item_dict['Line No_'])
            else:
                print(f"No line items found for Purchase No_: {no_}")
            
            cursor.close()  # Close cursor AFTER processing all rows
        
    except pyodbc.Error as e:
        if _purchase_debug_enabled():
            _purchase_debug_print(
                f"Error querying table {current_table} for Purchase No_ {no_}: {str(e)}"
            )
        else:
            print(f"Error fetching line items: {str(e)}")
        raise PurchaseDatabaseQueryError(current_table, e) from e

    return items_list


def _gst_registration_state_code(gst_number, column_name, no_):
    value = str(gst_number or "").strip()
    state_code = value[:2]
    if len(state_code) != 2 or not state_code.isdigit():
        raise ValueError(
            f"Invalid {column_name} for Document No_: {no_}"
        )
    return state_code


def purchase_gst_jurisdiction_type(vendor_gst_no, location_gst_no, no_, vendor_state_code=None):
    """Decide interstate (1, IGST) or intrastate (0, SGST/CGST) from GSTIN state codes."""
    if str(vendor_gst_no or "").strip():
        vendor_state = _gst_registration_state_code(
            vendor_gst_no, "Vendor GST Reg_ No_", no_
        )
    else:
        if vendor_state_code is None:
            raise ValueError(
                f"Invalid Vendor GST Reg_ No_ and State for Document No_: {no_}"
            )
        try:
            vendor_state = f"{int(vendor_state_code):02d}"
        except (TypeError, ValueError):
            raise ValueError(
                f"Invalid Vendor State Code for Document No_: {no_}"
            )
        if len(vendor_state) != 2:
            raise ValueError(
                f"Invalid Vendor State Code for Document No_: {no_}"
            )

    location_state = _gst_registration_state_code(
        location_gst_no, "Location GST Reg_ No_", no_
    )
    return 1 if vendor_state != location_state else 0


def fetch_purchase_gst_details(cursor, no_):
    current_table = PURCHASE_HSN_GST_TABLE
    purchase_gst_query = f"""
        SELECT [GST Group Code]
        FROM {PURCHASE_HSN_GST_TABLE}
        WHERE [Document No_] = ?
        ORDER BY [Line No_] ASC
    """
    _purchase_debug_print(f"Querying table {current_table} for Purchase No_: {no_}")
    try:
        cursor.execute(purchase_gst_query, (no_,))
    except pyodbc.Error as exc:
        raise PurchaseDatabaseQueryError(current_table, exc) from exc
    purchase_gst_rows = cursor.fetchall()
    if not purchase_gst_rows:
        raise ValueError(f"No purchase GST rows found for Document No_: {no_}")

    gst_group_code = next(
        (
            str(row[0]).strip()
            for row in purchase_gst_rows
            if str(row[0] or "").strip()
        ),
        "",
    )
    if not gst_group_code:
        return {
            "GST Group Code": "",
            "GST Jurisdiction Type": None,
            "GST Rate": None,
        }

    gst_description_query = f"""
        SELECT [Description]
        FROM {GST_CODE_TABLE}
        WHERE [Code] = ?
    """
    current_table = GST_CODE_TABLE
    _purchase_debug_print(f"Querying table {current_table} for GST Group code: {gst_group_code}")
    try:
        cursor.execute(gst_description_query, (gst_group_code,))
    except pyodbc.Error as exc:
        raise PurchaseDatabaseQueryError(current_table, exc) from exc
    gst_description_row = cursor.fetchone()
    if not gst_description_row or not gst_description_row[0]:
        raise ValueError(f"No GST description found for GST Group code: {gst_group_code}")

    percentage_match = re.search(r"(\d+(?:\.\d+)?)\s*%", str(gst_description_row[0]))
    if not percentage_match:
        raise ValueError(
            f"Could not find a GST percentage in description for GST Group code: "
            f"{gst_group_code}"
        )

    return {
        "GST Group Code": gst_group_code,
        "GST Jurisdiction Type": None,
        "GST Rate": float(percentage_match.group(1)),
    }

def extract_name_from_email(email):
    if '@' not in email:
        return ""
    name_part = email.split('@')[0].strip()
    if '.' in name_part:
        words = name_part.split('.')
        if len(words) >= 2:
            name_words = [word.capitalize() for word in words[:2]]
            return ' '.join(name_words)
    return name_part.capitalize()
 
def fix_purchase_order_email_status():
    conn = None
    cursor = None
    
    try:
        with pyodbc.connect(get_odbc_connection_string()) as conn:
            cursor = conn.cursor()
            if not conn:
                print("Failed to connect to database")
                return
            
            fix_query = f"""
                SELECT pe.[No_]
                FROM {PURCHASE_EMAIL_TABLE} pe
                INNER JOIN {PURCHASE_HEADER_MAIN} ost ON pe.[No_] = ost.[No_]
                WHERE 
                    ost.[Status] = 0
                    AND pe.[Email Send] = '1'
            """
            cursor.execute(fix_query)
            rows_to_fix = cursor.fetchall()
            
            if rows_to_fix:
                print(f"Found {len(rows_to_fix)} records with open status but email is sent. Fixing them now...")
                for row in rows_to_fix:
                    update_fix_query = f"""
                        UPDATE {PURCHASE_EMAIL_TABLE}
                        SET [Email Send] = '0'
                        WHERE [No_] = ?
                    """
                    cursor.execute(update_fix_query, (row[0],))
                    print(f"  Updated Purchase No_: {row[0]}")
                conn.commit()
                print("Fix completed successfully.\n")
            else:
                # No rows to fix, silently continue
                pass
                
    except Exception as e:
        print(f"Error in fix_purchase_order_email_status: {str(e)}")
        # Don't raise exception, just log and continue



def _process_one_pending_purchase_email(conn, email_row):
    no_ = email_row[0]
    # Fetch related data from the main header table
    cursor2 = conn.cursor()
    query_main = f"""
            SELECT {PURCHASE_HEADER_MAIN_SELECT}
            FROM {PURCHASE_HEADER_MAIN}
            WHERE [No_] = ?
        """
    current_table = PURCHASE_HEADER_MAIN
    _purchase_debug_print(f"Querying table {current_table} for Purchase No_: {no_}")
    cursor2.execute(query_main, (no_,))
    main_colnames = [c[0] for c in cursor2.description]
    main_row = cursor2.fetchone()
    main_rd = dict(zip(main_colnames, main_row)) if main_row else {}

    state_query = f"""
        SELECT [State]
        FROM {PURCHASE_HEADER_STATE}
        WHERE [No_] = ?
    """
    current_table = PURCHASE_HEADER_STATE
    _purchase_debug_print(f"Querying table {current_table} for Purchase No_: {no_}")
    cursor2.execute(state_query, (no_,))
    state_data = cursor2.fetchone()

    print(f"   State Data: {state_data}")

    gst_query = f"""
        SELECT [Vendor GST Reg_ No_], [Location GST Reg_ No_]
        FROM {PURCHASE_HEADER_GST}
        WHERE [No_] = ?
    """
    current_table = PURCHASE_HEADER_GST
    _purchase_debug_print(f"Querying table {current_table} for Purchase No_: {no_}")
    cursor2.execute(gst_query, (no_,))
    gst_data = cursor2.fetchone()

    payment_terms_query = f"""
        SELECT [Description]
        FROM {PAYMENT_TERMS_CODE_TABLE}
        WHERE [Code] = ?    
    """
    current_table = PAYMENT_TERMS_CODE_TABLE
    _purchase_debug_print(f"Querying table {current_table} for payment terms")
    cursor2.execute(payment_terms_query, (main_rd.get("Payment Terms Code"),))
    payment_terms_data = cursor2.fetchone()
    payment_terms_description = payment_terms_data[0] if payment_terms_data else ""

    shipment_method_query = f"""
        SELECT [Description]
        FROM {SHIPMENT_METHOD_TABLE}
        WHERE [Code] = ?
    """

    current_table = SHIPMENT_METHOD_TABLE
    _purchase_debug_print(f"Querying table {current_table} for shipment method")
    cursor2.execute(shipment_method_query, (main_rd.get("Shipment Method Code"),))
    shipment_method_data = cursor2.fetchone()
    shipment_method = shipment_method_data[0] if shipment_method_data else ""


    transaction_specification_query = f"""
        SELECT [Text]
        FROM {TRANSACTION_SPECIFICATION_TABLE}
        WHERE [Code] = ?
    """
    current_table = TRANSACTION_SPECIFICATION_TABLE
    _purchase_debug_print(f"Querying table {current_table} for transaction specification")
    cursor2.execute(transaction_specification_query, (main_rd.get("Transaction Specification"),))
    transaction_specification_data = cursor2.fetchone()
    transaction_specification = transaction_specification_data[0] if transaction_specification_data else ""

    purchase_comments_query = f"""
        SELECT [Comment]
        FROM {PURCHASE_COMMENTS_TABLE}
        WHERE [No_] = ?
        ORDER BY [Line No_] ASC
    """
    current_table = PURCHASE_COMMENTS_TABLE
    _purchase_debug_print(f"Querying table {current_table} for Purchase No_: {no_}")
    cursor2.execute(purchase_comments_query, (no_,))
    purchase_comments = "\n".join(
        str(comment_row[0]).strip()
        for comment_row in cursor2.fetchall()
        if comment_row[0] is not None and str(comment_row[0]).strip()
    )
    vendor_gst_reg_no = str(gst_data[0]).strip() if gst_data and gst_data[0] else ""
    location_gst_reg_no = str(gst_data[1]).strip() if gst_data and gst_data[1] else ""
    state_info = get_state_info(state_data[0]) if state_data else {}
    try:
        purchase_gst_details = fetch_purchase_gst_details(cursor2, no_)
    except ValueError:
        purchase_gst_details = {
            "GST Group Code": "",
            "GST Jurisdiction Type": None,
            "GST Rate": None,
        }

    if purchase_gst_details.get("GST Group Code"):
        try:
            purchase_gst_details["GST Jurisdiction Type"] = purchase_gst_jurisdiction_type(
                vendor_gst_reg_no,
                location_gst_reg_no,
                no_,
                state_info.get("state_code") if state_info else None,
            )
        except (TypeError, ValueError):
            purchase_gst_details = {
                "GST Group Code": "",
                "GST Jurisdiction Type": None,
                "GST Rate": None,
            }

    order_date = main_rd.get("Order Date")
    buy_from_vendor_no = main_rd.get("Pay-to Vendor No_")
    buy_from_vendor_name = main_rd.get("Buy-from Vendor Name")
    buy_from_address = main_rd.get("Buy-from Address")
    buy_from_city = main_rd.get("Buy-from Contact")
    buy_from_post_code = main_rd.get("Buy-from Post Code")
    state = state_info.get("state_name", "") if state_info else ""
    vendor_state_code = ""
    vendor_gst_state_code = str(vendor_gst_reg_no or "").strip()[:2]
    if len(vendor_gst_state_code) == 2 and vendor_gst_state_code.isdigit():
        vendor_state_code = vendor_gst_state_code
    elif state_info:
        fallback_state_code = state_info.get("state_code")
        if fallback_state_code is not None:
            vendor_state_code = f"{int(fallback_state_code):02d}"
    payment_terms_code = main_rd.get("Payment Terms Code")
    approver_email = email_row[1]
    creator_email = email_row[2]
    assigned_user_id = main_rd.get("Assigned User ID")
    creator_name = (
        _format_assigned_user_name(assigned_user_id)
        or extract_name_from_email(creator_email)
    )

    header_data = {
        'Document Type': 1,  # Default to 1
        'No_': email_row[0],
        'Order Date': order_date,
        'Buy-from Vendor No_': buy_from_vendor_no,
        'Buy-from Vendor Name': buy_from_vendor_name,
        'Buy-from Address': buy_from_address,
        'Buy-from City': buy_from_city,
        'Buy-from Post Code': buy_from_post_code,
        'State': state,
        'Vendor State Code': vendor_state_code,
        'Vendor GST Reg_ No_': vendor_gst_reg_no,
        'Location GST Reg_ No_': location_gst_reg_no,
        'Payment Terms Code': payment_terms_code,
        'Payment Terms Description': payment_terms_description,
        'Shipment Method': shipment_method,
        'Transaction Specification': transaction_specification,
        'Purchase Comments': purchase_comments,
        **purchase_gst_details,
        'Approver Mail ID': approver_email,
        'Creator Mail ID': creator_email,
        'Assigned User ID': assigned_user_id,
        'Creator Name': creator_name,
    }

    items_list = fetch_purchase_line_items(email_row[0])

    print(f"Header Data : {header_data}")
    print(f"Line Items : {items_list}")
    print(f"Processing data with No : {email_row[0]}")

    current_time = get_utc_timestamp()

    approver_email_id = email_row[1]
    approver_missing = not approver_email_id or not str(approver_email_id).strip()
    creator_missing = not creator_email or not str(creator_email).strip()
    if creator_missing:
        print(f"❌ Invalid Creator Email ID for Order No: {email_row[0]}")
        notify_missing_creator(MODULE_PURCHASE_ORDER, email_row[0])
    if approver_missing:
        print(f"❌ Invalid Approver Email ID for Order No: {email_row[0]}")
        notify_missing_approver(MODULE_PURCHASE_ORDER, email_row[0])
    if approver_missing or creator_missing:
        print(f"Skipping Purchase Order {email_row[0]}; database not updated.")
        return

    if approver_email_id and str(approver_email_id).strip():
        # Send email first; update DB only on successful send
        email_sent = send_purchase_approval_email(header_data, items_list)
        if email_sent:
            update_query = f"""
             UPDATE {PURCHASE_EMAIL_TABLE}
             SET [Email Send] = 1,
                 [Emaill Status] = 'sent for approval',
                 [Timestamps] = ?
             WHERE [No_] = ?
             """
            execute_update_with_retry(
                update_query,
                (current_time, email_row[0]),
                operation_name=f"Purchase approval-email status update for {email_row[0]}",
            )
            clear_missing_approver(MODULE_PURCHASE_ORDER, email_row[0])
            clear_missing_creator(MODULE_PURCHASE_ORDER, email_row[0])
            print(f"✅ Successfully processed Domestic order: {no_}")
        else:
            print(
                f"❌ Email sending failed for Order No: {email_row[0]}; "
                "database not updated."
            )


def check_purchase_order_pending_emails():
    conn = None
    cursor = None
    current_table = f"{PURCHASE_EMAIL_TABLE}, {PURCHASE_HEADER_MAIN}"
    
    try:
        with pyodbc.connect(get_odbc_connection_string()) as conn:
            cursor = conn.cursor()
            if not conn:
                print("Failed to connect to database")
                return

            sweep_module_order_alerts(MODULE_PURCHASE_ORDER)
            
            # STEP 2: Continue with the original query
            query = f"""
                SELECT 
                  pe.[No_],
                  pe.[Approver Mail ID],
                  pe.[Creator Mail ID]
                FROM {PURCHASE_EMAIL_TABLE} pe
                INNER JOIN {PURCHASE_HEADER_MAIN} ost ON pe.[No_] = ost.[No_]
                WHERE 
                    ost.[Status] = 2
                    AND (
                        pe.[Email Send] = '0'
                        OR pe.[Email Send] IS NULL
                        OR pe.[Email Send] = ''
                    )
            """
            
            _purchase_debug_print(f"Querying tables {current_table} for pending purchase emails")
            cursor.execute(query)
            pending_emails = cursor.fetchall()
            
            if pending_emails:
                print(f"Found {len(pending_emails)} pending emails to process")

                for email_row in pending_emails:
                    no_ = email_row[0]  # Assuming column 0 is "No_"
                    print(f"Processing Purchase No_: {no_}")
                    try:
                        _process_one_pending_purchase_email(conn, email_row)
                    except Exception as order_error:
                        print(f"❌ Error processing Purchase No_ {no_}: {order_error}")
                        print(f"Skipping Purchase No_ {no_} and continuing with the remaining orders.")
                        try:
                            conn.rollback()
                        except Exception:
                            pass
                        continue

                conn.commit()
                print("Successfully processed all pending emails")
            else:
                print("No pending email found in purchase orders")

            # STEP 3: Continue with status zero query
            # status_zero_query = f"""
            #     SELECT pe.[No_]
            #     FROM {PURCHASE_EMAIL_TABLE} pe
            #     INNER JOIN {PURCHASE_HEADER_MAIN} ost ON pe.[No_] = ost.[No_]
            #     WHERE 
            #         ost.[Status] = 0
            #         AND (
            #             pe.[Emaill Status] = 'pending' 
            #             OR pe.[Emaill Status] = 'Pending'
            #             OR pe.[Emaill Status] = '' 
            #             OR pe.[Emaill Status] IS NULL
            #         )
            #     """
            # cursor.execute(status_zero_query)
            # unsubmitted_records = cursor.fetchall()
            
            # if unsubmitted_records:
            #     print(f"\n{'='*60}")
            #     print(f"Found {len(unsubmitted_records)} Purchase order records not sent for approval.")
            #     print(f"{'='*60}")
            # # Show only first 5 records
            # for record in unsubmitted_records[:5]:
            #     print(f"  Purchase Order No_: {record[0]}")
            # if len(unsubmitted_records) > 5:
            #     print(f"  ... and {len(unsubmitted_records) - 5} more record(s)")
            # print(f"{'='*60}\n")
                
    except PurchaseDatabaseQueryError as e:
        if _purchase_debug_enabled():
            _purchase_debug_print(
                f"Database error while querying table {e.table_name}: {e.original_error}"
            )
        else:
            print(f"Database error: {e.original_error}")
        report_checker_exception(MODULE_PURCHASE_ORDER, e)
        if conn:
            conn.rollback()
    except pyodbc.Error as e:
        if _purchase_debug_enabled():
            _purchase_debug_print(
                f"Database error while querying table {current_table}: {str(e)}"
            )
        else:
            print(f"Database error: {str(e)}")
        report_checker_exception(MODULE_PURCHASE_ORDER, e)
        if conn:
            conn.rollback()
    except Exception as e:
        print(f"Error checking pending emails while querying table {current_table}: {str(e)}")
        report_checker_exception(MODULE_PURCHASE_ORDER, e)
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def send_purchase_approval_email(data, line_items):
    """Send approval email for a purchase requisition"""
    try:
        print(f"[DEBUG] Preparing to send approval email for document: {data.get('No_', '')}")
        print(f"[DEBUG] Full purchase_req dict: {json.dumps(data, default=str, indent=2)}")
        smtp_server = os.getenv("SMTP_SERVER")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        smtp_user = os.getenv("SMTP_USERNAME")
        smtp_password = os.getenv("SMTP_PASSWORD")
    
        msg = MIMEMultipart('alternative')
        msg['From'] = smtp_user
        recipient_email = data.get('Approver Mail ID')
        print(f"[DEBUG] Recipient email for document {data.get('No_', '')}: {recipient_email}")
        msg['To'] = recipient_email
        # msg['To'] = "divyeshparmar0909@gmail.com" # For testing purposes, override recipient email
        subject_text = (
            f"Purchase Order Approval Required - {data.get('No_', '')}"
            f" - by {data.get('Creator Name', '')}"
        )
        msg['Subject'] = subject_text
        base_url = os.getenv('BASE_URL', 'http://localhost:5000')
        req_id = data.get('No_', '')
        encrypted_req_id = encrypt(str(req_id))
        body_html = f"""
        <html>
        <body style='font-family: Arial, sans-serif;'>
        <p>Dear Approver,</p>
        <p>A new purchase request requires your approval:</p>
        <table border='1' style='border-collapse: collapse; margin: 20px 0;'>
            <tr><td><strong>Document No:</strong></td><td>{data.get('No_', '')}</td></tr>
            <tr><td><strong>Order Date:</strong></td><td>{data.get('Order Date', '')}</td></tr>
            <tr><td><strong>Vendor:</strong></td><td>{data.get('Buy-from Vendor Name', '')}</td></tr>
            <tr><td><strong>Vendor GST:</strong></td><td>{data.get('Vendor GST Reg_ No_', '')}</td></tr>
        </table>
        <p>Please review the attached PDF and take action:</p>
        <div style='margin: 30px 0;'>
            <a href='{base_url}/purchase-email-approve/{encrypted_req_id}' 
               style='background-color: #28a745; color: white; padding: 12px 24px; text-decoration: none; margin-right: 10px; border-radius: 4px;'>
               ✓ APPROVE
            </a>
            <a href='{base_url}/purchase-email-reject/{encrypted_req_id}' 
               style='background-color: #dc3545; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px;'>
               ✗ REJECT
            </a>
        </div>
        <p>Best regards,<br>
        Transpek Industry Ltd.</p>
        </body>
        </html>
        """
        msg.attach(MIMEText(body_html, 'html'))
        
        #Generating Purchase order PDF
        from purchase_order_pdf_generator import generate_purchase_order_pdf_main

        pdf_buffer = generate_purchase_order_pdf_main(
            data,
            line_items,
            "purchase_order.pdf"
        )

        from email.mime.application import MIMEApplication
        pdf_attachment = MIMEApplication(pdf_buffer.getvalue(), _subtype='pdf')
        pdf_attachment.add_header('Content-Disposition','attachment',filename=f'Purchase_Order_{req_id}.pdf')
        msg.attach(pdf_attachment)
        
        print(f"[DEBUG] Attempting SMTP send for document {req_id}...")
        try:
            smtp_send_message(msg, retries=4)  # Initial attempt plus 3 retries.
        except Exception as e:
            print(f"Error sending email for Document No {data.get('No_','')}")
            print(f"Error : {e}")
            return False

        print(f"✅ Approval email sent for document {data.get('No_', '')}")
        return True
    
    except Exception as e:
        print(f"Error occured in send email function....")
        print(f"Error : {e}")
        return False

def send_purchase_response_email_to_creator(request_id, response_status, reason=None, timestamp=None):
    """Send response email to creator after approval/rejection"""
    try:
        creator_email = None
        sql = f"""SELECT [Creator Mail ID] FROM {PURCHASE_EMAIL_TABLE} WHERE [No_] = ?"""
        try:
            with pyodbc.connect(get_odbc_connection_string(), timeout=30) as conn:
                 cursor = conn.cursor()
                 cursor.execute(sql, request_id)
                 row = cursor.fetchone()
            if row:
                creator_email = row[0]

        except Exception as e:
            print(f"Error occurred while fetching creator email: {e}")
            return False

        if not creator_email or not str(creator_email).strip():
            print(f"ERROR: Creator email not found for purchase document {request_id}")
            notify_missing_creator(MODULE_PURCHASE_ORDER, request_id)
            return False

        smtp_server = os.getenv("SMTP_SERVER")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        smtp_user = os.getenv("SMTP_USERNAME")
        smtp_password = os.getenv("SMTP_PASSWORD")
        
        if not all([smtp_server, smtp_user, smtp_password]):
            print("ERROR: Email configuration incomplete")
            return False
        
        # Create email message
        msg = MIMEMultipart('alternative')
        msg['From'] = smtp_user
        msg['To'] = creator_email
        msg['Subject'] = f"Response for Document {request_id}"
        
        response_time_ist = format_utc_timestamp_as_ist(timestamp or get_utc_timestamp())

        # Create email body
        body_html = f"""
        <html>
        <body style='font-family: Arial, sans-serif;'>
        <p>Dear User,</p>
        <p>Your document has been processed with the following response:</p>
        <table border='1' style='border-collapse: collapse; margin: 20px 0;'>
            <tr><td><strong>Document No:</strong></td><td>{request_id}</td></tr>
            <tr><td><strong>Response:</strong></td><td style='color: {"green" if "Approved" in response_status else "red"}'>{response_status}</td></tr>
            {f"<tr><td><strong>Reason:</strong></td><td>{reason}</td></tr>" if reason else ""}
            <tr><td><strong>Response Time:</strong></td><td>{response_time_ist}</td></tr>
        </table>
        <p>Best regards,<br>
        Transpek Industry Ltd.</p>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(body_html, 'html'))
        
        # Send email (with DNS/network retries)
        try:
            smtp_send_message(msg)
        except Exception as e:
            print(f"ERROR: Failed to send purchase response email for {request_id}: {e}")
            return False

        clear_missing_creator(MODULE_PURCHASE_ORDER, request_id)

        try:
            # Email sent successfully, update the response flag.
            sql = f"""
                UPDATE {PURCHASE_EMAIL_TABLE}
                SET [Response Mail Send] = ?
                WHERE [No_] = ?
            """
            execute_update_with_retry(
                sql,
                (1, request_id),
                operation_name=f"Purchase response-mail status update for {request_id}",
            )
        except Exception as e:
            print(f"WARNING: Email sent but Response Mail Send update failed for {request_id}: {e}")
        
        print(f"✅ Response email sent to creator {creator_email} for document {request_id}")
        return True
        
    except Exception as e:
        print(f"ERROR: Failed to send response email to creator: {e}")
        return False

def get_purchase_request_data_by_id(request_id):
    query = f"SELECT * FROM {PURCHASE_HEADER_MAIN} WHERE [No_] = :request_id"
    query_for_email_data =  f"SELECT * FROM {PURCHASE_EMAIL_TABLE} WHERE [No_] = :request_id"
    params = {"request_id": str(request_id)}

    engine = get_engine()
    with engine.connect() as connection:
        result_header = connection.execute(text(query), params).fetchone()
        result_email = connection.execute(text(query_for_email_data), params).fetchone()

    if result_header or result_email:
        # Convert results to dictionaries (if not None)
        header_data = dict(result_header._mapping) if result_header else None
        email_data = dict(result_email._mapping) if result_email else None
        return {
            "header_data": header_data,
            "email_data": email_data
        }
    return None
