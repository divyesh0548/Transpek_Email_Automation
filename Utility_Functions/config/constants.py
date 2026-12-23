from datetime import datetime

# for  DB_DATABASE=BC21_UAT_07092024
# PURCHASE_REQ_TABLE = "[dbo].[Chemical Industry$TPT_IM Purch_ Req_ Header$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"
# PURCHASE_REQ_LINE_TABLE = "[dbo].[Chemical Industry$TPT_IM Requisition Line$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"
# EMAIL_TRACKING_TABLE = "[dbo].[email_tracking]"

# #Purchase header tables
# PURCHASE_HEADER_MAIN = "[dbo].[Chemical Industry$Purchase Header$437dbf0e-84ff-417a-965d-ed2bb9650972]"
# PURCHASE_HEADER_GST = "[dbo].[Chemical Industry$Purchase Header$db643212-b7fb-4dd4-b5a8-cb44ac714461]"
# PURCHASE_HEADER_STATE = "[dbo].[Chemical Industry$Purchase Header$d3c551dd-5903-4194-b153-04ced9d29a2c]"
# PURCHASE_LINE_TABLE = "[dbo].[Chemical Industry$Purchase Line$437dbf0e-84ff-417a-965d-ed2bb9650972]"
# PURCHASE_EMAIL_TABLE = "[dbo].[Chemical Industry$Purchase Header$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"

# #Sales Order Tables
# SALES_ORDER_MAIN = "[dbo].[Chemical Industry$Sales Header$437dbf0e-84ff-417a-965d-ed2bb9650972]"
# SALES_ORDER_GST= "[dbo].[Chemical Industry$Sales Header$db643212-b7fb-4dd4-b5a8-cb44ac714461]"
# SALES_ORDER_ITEMS_TABLE = "[dbo].[Chemical Industry$Sales Line$437dbf0e-84ff-417a-965d-ed2bb9650972]"
# SALES_ORDER_SECONDARY_ITEMS_TABLE = "[dbo].[Chemical Industry$Sales Line$2c8bdb6b-2746-4102-bf7e-ec79c8aa93b7]"
# SALES_PERSON_TABLE = "[dbo].[Chemical Industry$Salesperson_Purchaser$437dbf0e-84ff-417a-965d-ed2bb9650972]"
# SALES_ORDER_EMAIL_TABLE = "[dbo].[Transpek Industry Limited$Sales Header$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"
# SALES_ORDER_SHIPMENT_TABLE = "[dbo].[Chemical Industry$Sales Header$2c8bdb6b-2746-4102-bf7e-ec79c8aa93b7]"
# SALES_ORDER_TPK_DETAILS_TABLE = "[dbo].[Chemical Industry$Sales Header$114fe92f-996b-45f0-93bb-c0d5b6bf206e]"
# SALES_ORDER_SHIP_TO_ADDRESS_TABLE = "[dbo].[Chemical Industry$Ship-to Address$437dbf0e-84ff-417a-965d-ed2bb9650972]"
# SALES_ORDER_CUSTOMER_TABLE = "[dbo].[Chemical Industry$Customer$437dbf0e-84ff-417a-965d-ed2bb9650972]"


# #JOB Card Tables
# JOB_CARD_MAIN_TABLE = "[dbo].[Chemical Industry$Job$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"
# JOB_CARD_SECONDARY_TABLE = "[dbo].[Chemical Industry$Job$437dbf0e-84ff-417a-965d-ed2bb9650972]"
# JOB_WORK_ITEMS_TABLE = "[dbo].[Chemical Industry$Job Task$437dbf0e-84ff-417a-965d-ed2bb9650972]"






#For DB_DATABASE=BC210_Bckup04272025

PURCHASE_REQ_TABLE = "[dbo].[Transpek Industry Limited$TPT_IM Purch_ Req_ Header$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"
PURCHASE_REQ_LINE_TABLE = "[dbo].[Transpek Industry Limited$TPT_IM Purch_ Requisition Line$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"

#Purchase header tables
PURCHASE_HEADER_MAIN = "[dbo].[Transpek Industry Limited$Purchase Header$437dbf0e-84ff-417a-965d-ed2bb9650972]"
PURCHASE_HEADER_GST = "[dbo].[Transpek Industry Limited$Purchase Header$db643212-b7fb-4dd4-b5a8-cb44ac714461]"
PURCHASE_HEADER_STATE = "[dbo].[Transpek Industry Limited$Purchase Header$d3c551dd-5903-4194-b153-04ced9d29a2c]"
PURCHASE_LINE_TABLE = "[dbo].[Transpek Industry Limited$Purchase Line$437dbf0e-84ff-417a-965d-ed2bb9650972]"
PURCHASE_EMAIL_TABLE = "[dbo].[Transpek Industry Limited$Purchase Header$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"
PURCHASE_COMMENTS_TABLE = "[dbo].[Transpek Industry Limited$Purch_ Comment Line$437dbf0e-84ff-417a-965d-ed2bb9650972]"
PURCHASE_HSN_GST_TABLE = "[dbo].[Transpek Industry Limited$Purchase Line$db643212-b7fb-4dd4-b5a8-cb44ac714461]"

#Sales Order Tables
SALES_ORDER_MAIN = "[dbo].[Transpek Industry Limited$Sales Header$437dbf0e-84ff-417a-965d-ed2bb9650972]"
SALES_ORDER_GST= "[dbo].[Transpek Industry Limited$Sales Header$db643212-b7fb-4dd4-b5a8-cb44ac714461]"
SALES_ORDER_ITEMS_TABLE = "[dbo].[Transpek Industry Limited$Sales Line$437dbf0e-84ff-417a-965d-ed2bb9650972]"
SALES_ORDER_SECONDARY_ITEMS_TABLE = "[dbo].[Transpek Industry Limited$Sales Line$2c8bdb6b-2746-4102-bf7e-ec79c8aa93b7]"
SALES_PERSON_TABLE = "[dbo].[Transpek Industry Limited$Salesperson_Purchaser$437dbf0e-84ff-417a-965d-ed2bb9650972]"
SALES_ORDER_EMAIL_TABLE = "[dbo].[Transpek Industry Limited$Sales Header$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"
SALES_ORDER_SHIPMENT_TABLE = "[dbo].[Transpek Industry Limited$Sales Header$2c8bdb6b-2746-4102-bf7e-ec79c8aa93b7]"
SALES_ORDER_TPK_DETAILS_TABLE = "[dbo].[Transpek Industry Limited$Sales Header$114fe92f-996b-45f0-93bb-c0d5b6bf206e]"
SALES_ORDER_SHIP_TO_ADDRESS_TABLE = "[dbo].[Transpek Industry Limited$Ship-to Address$437dbf0e-84ff-417a-965d-ed2bb9650972]"
SALES_ORDER_CUSTOMER_TABLE = "[dbo].[Transpek Industry Limited$Customer$437dbf0e-84ff-417a-965d-ed2bb9650972]"
SALES_HSN_GST_TABLE = "[dbo].[Transpek Industry Limited$Sales Line$db643212-b7fb-4dd4-b5a8-cb44ac714461]"

DKB_TABLE = "[dbo].[Transpek Industry Limited$DBK Rate$2c8bdb6b-2746-4102-bf7e-ec79c8aa93b7]"


#Transport method/Payment terms code table
TRANSPORT_METHOD_CODE_TABLE = "[dbo].[Transpek Industry Limited$Transport Method$437dbf0e-84ff-417a-965d-ed2bb9650972]"
PAYMENT_TERMS_CODE_TABLE = "[dbo].[Transpek Industry Limited$Payment Terms$437dbf0e-84ff-417a-965d-ed2bb9650972]"
SHIPMENT_METHOD_TABLE = "[dbo].[Transpek Industry Limited$Shipment Method$437dbf0e-84ff-417a-965d-ed2bb9650972]"
TRANSACTION_SPECIFICATION_TABLE = "[dbo].[Transpek Industry Limited$Transaction Specification$437dbf0e-84ff-417a-965d-ed2bb9650972]"


#JOB Card Tables
JOB_CARD_MAIN_TABLE = "[dbo].[Transpek Industry Limited$Job$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"
JOB_CARD_SECONDARY_TABLE = "[dbo].[Transpek Industry Limited$Job$437dbf0e-84ff-417a-965d-ed2bb9650972]"
JOB_WORK_ITEMS_TABLE = "[dbo].[Transpek Industry Limited$Job Task$437dbf0e-84ff-417a-965d-ed2bb9650972]"
JOB_TASK_COSTING_TABLE = "[dbo].[Transpek Industry Limited$Job Planning Line$437dbf0e-84ff-417a-965d-ed2bb9650972]"

#Reminder Duration Table
REMINDER_DURATION_TABLE = "[dbo].[Transpek Industry Limited$reminder_duration$114fe92f-996b-45f1-94bb-c0d5b6ba317e]"

#Approval Entry Table
APPROVAL_ENTRY_TABLE = "[dbo].[Transpek Industry Limited$Approval Entry$437dbf0e-84ff-417a-965d-ed2bb9650972]"

#Restriction Records Table
RESTRICTION_RECORDS_TABLE = "[dbo].[Transpek Industry Limited$Restricted Record$437dbf0e-84ff-417a-965d-ed2bb9650972]"

#Country region codes table
COUNTRY_REGION_CODES_TABLE = "[dbo].[Transpek Industry Limited$Country_Region$437dbf0e-84ff-417a-965d-ed2bb9650972]"

#Entry/Exit points table
ENTRY_EXIT_POINTS_TABLE = "[dbo].[Transpek Industry Limited$Entry_Exit Point$437dbf0e-84ff-417a-965d-ed2bb9650972]"

#Code-City Table
CODE_CITY_TABLE = "[dbo].[Transpek Industry Limited$Post Code$437dbf0e-84ff-417a-965d-ed2bb9650972]"

#GST Code table
GST_CODE_TABLE = "[dbo].[Transpek Industry Limited$GST Group$db643212-b7fb-4dd4-b5a8-cb44ac714461]"

# Specification code and description table
SPECIFICATION_CODE_TABLE = "[dbo].[QC Specification Line$cea8e57e-050e-4880-840c-454ceb2e3f18]"

# Item Master table 
ITEM_MASTER_TABLE = "[dbo].[Transpek Industry Limited$Item$cea8e57e-050e-4880-840c-454ceb2e3f18]"

START_TIMESTAMP = datetime.now()