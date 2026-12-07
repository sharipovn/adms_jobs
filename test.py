from functions import *
from queries import *
from vars import * 

#----------------------------------------------AREA INFORMATION----------------------------------------------
#run_task(AREA_INFORMATION_SOURCE_NAME,OR_R_AREA_INFORMATION_REPORT,AREA_INFORMATION_TARGET_TABLE,PG_CAS_AREA_INFORMATION_INSERT)
#----------------------------------------------TR_LOAD_PROFILE_REPORT----------------------------------------------
#run_task(TR_LOAD_PROFILE_REPORT_SOURCE_NAME,OR_TR_LOAD_PROFILE_REPORT,TR_LOAD_PROFILE_REPORT_TARGET_TABLE,PG_CAS_TR_LOAD_PROFILE_INSERT)
#----------------------------------------------BALANCE_METER_CALCULATING_REPORT---------------------------------------------
#run_task(BALANCE_METER_CALCULATING_REPORT_SOURCE_NAME,OR_BALANCE_METER_CALCULATING_REPORT,BALANCE_METER_CALCULATING_REPORT_TARGET_TABLE,PG_CAS_BALANCE_METER_CALCULATING_INSERT)
#------------------------------------------------------------------DIRECT_METER_REPORT-------------------------------------------------------------------------------------------------------------
#run_task(DIRECT_METER_REPORT_SOURCE_NAME,OR_DIRECT_METER_REPORT,DIRECT_METER_REPORT_TARGET_TABLE,PG_CAS_DIRECT_METER_REPORT_INSERT)
#-------------------------------------------------------------------------COMMISSIONING_STATUS_LAST_3DAYS_SOURCE_NAME------------------------------------------------------------------------------------------------------
# run_task(COMMISSIONING_STATUS_LAST_3DAYS_SOURCE_NAME,
#           OR_COMMISSIONING_STATUS_LAST_3DAYS,
#           COMMISSIONING_STATUS_LAST_3DAYS_TARGET_TABLE,
#           PG_CAS_COMMISSIONING_STATUS_LAST_3DAYS_INSERT)
#----------------------------------------------------------------------------------------NO_METER_DATA_REPORT_SOURCE_NAME---------------------------------------------------------------------------------------
# run_task(NO_METER_DATA_REPORT_SOURCE_NAME,
#          OR_NO_METER_DATA_REPORT,
#          NO_METER_DATA_REPORT_TARGET_TABLE,
#          PG_CAS_NO_METER_DATA_REPORT_INSERT)


#--------------------------------------------------------------------------NOT_COM_METERS_SOURCE_NAME----------------------------------------
#run_task(NOT_COM_METERS_SOURCE_NAME, OR_NOT_COM_METERS, NOT_COM_METERS_TARGET_TABLE, PG_CAS_NOT_COM_METERS_INSERT)

#--------------------------------------------------------------------------RELAY_STATUS_STATISTICS----------------------------------------
#run_task(RELAY_STATUS_STATISTICS_SOURCE_NAME, OR_RELAY_STATUS_STATISTICS, RELAY_STATUS_STATISTICS_TARGET_TABLE, PG_CAS_RELAY_STATUS_STATISTICS_INSERT)
#-----------------------------------------------------------------CAS_ALL_-----------------------------------------------------------
# run_task(CAS_ALL_SOURCE_NAME, OR_CAS_ALL, CAS_ALL_TARGET_TABLE, PG_CAS_ALL_INSERT)


#-----------------------------------------------------------------CAS_DAILY_DATA-----------------------------------------------------------
#run_task(CAS_DAILY_DATA_REPORT_SOURCE_NAME, OR_CAS_DAILY_DATA_REPORT, CAS_DAILY_DATA_REPORT_TARGET_TABLE, PG_CAS_DAILY_DATA_REPORT_INSERT)
#-----------------------------------------------------------------CAS_DAILY_DATA-----------------------------------------------------------


#-----------------------------------------------------------------BILLING_CAS_MISMATCH-----------------------------------------------------------
#run_task_pg(BILLING_CAS_MISMATCH_SOURCE_NAME, PG_BILLING_CAS_MISMATCH, BILLING_CAS_MISMATCH_TARGET_TABLE, PG_BILLING_CAS_MISMATCH_INSERT)


#-----------------------------------------------------------------CASDA_BOR_BILINGDA_YOQ-----------------------------------------------------------
#run_task_pg(CASDA_BOR_BILINGDA_YOQ_SOURCE_NAME, PG_CASDA_BOR_BILINGDA_YOQ, CASDA_BOR_BILINGDA_YOQ_TARGET_TABLE, PG_CASDA_BOR_BILINGDA_YOQ_INSERT)


#-----------------------------------------------------------------DUBLICATE_ASKUE_METERS-----------------------------------------------------------
#run_task_pg(DUBLICATE_ASKUE_METERS_SOURCE_NAME, PG_DUBLICATE_ASKUE_METERS, DUBLICATE_ASKUE_METERS_TARGET_TABLE, PG_DUBLICATE_ASKUE_METERS_INSERT)


#-----------------------------------------------------------------HET_BILLING_CUSTOMER_OTKL-----------------------------------------------------------
#run_task_pg(HET_BILLING_CUSTOMER_OTKL_SOURCE_NAME, PG_HET_BILLING_CUSTOMER_OTKL, HET_BILLING_CUSTOMER_OTKL_TARGET_TABLE, PG_HET_BILLING_CUSTOMER_OTKL_INSERT)


#-----------------------------------------------------------------ONLINE_DEVICE_MONITORING_REPORT-----------------------------------------------------------
#run_task(ONLINE_DEVICE_MONITORING_REPORT_SOURCE_NAME, OR_ONLINE_DEVICE_MONITORING_REPORT, ONLINE_DEVICE_MONITORING_REPORT_TARGET_TABLE, PG_CAS_ONLINE_DEVICE_MONITORING_REPORT_INSERT)


#-----------------------------------------------------------------BALANCE_METERING_DEVICES_REPORT-----------------------------------------------------------
#run_task(BALANCE_METERING_DEVICES_REPORT_SOURCE_NAME, OR_BALANCE_METERING_DEVICES_REPORT, BALANCE_METERING_DEVICES_REPORT_TARGET_TABLE, PG_CAS_BALANCE_METERING_DEVICES_REPORT_INSERT)


#-----------------------------------------------------------------CAS_PQ_SUMMARY-----------------------------------------------------------
run_task_cas_pq(CAS_PQ_SUMMARY_SOURCE_NAME, CAS_PQ_SUMMARY_TARGET_TABLE, PG_CAS_PQ_SUMMARY_INSERT, '01.12.2026')
run_task_cas_pq(CAS_PQ_SUMMARY_SOURCE_NAME, CAS_PQ_SUMMARY_TARGET_TABLE, PG_CAS_PQ_SUMMARY_INSERT, '02.12.2026')
run_task_cas_pq(CAS_PQ_SUMMARY_SOURCE_NAME, CAS_PQ_SUMMARY_TARGET_TABLE, PG_CAS_PQ_SUMMARY_INSERT, '03.12.2026')
run_task_cas_pq(CAS_PQ_SUMMARY_SOURCE_NAME, CAS_PQ_SUMMARY_TARGET_TABLE, PG_CAS_PQ_SUMMARY_INSERT, '04.12.2026')

