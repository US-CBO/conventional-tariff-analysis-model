""" Creates new countries for USMCA compliant trade and splits trade values and calculated duties accordingly. """

import pandas as pd

def create_usmca(trade_df, shares):    
    
    trade_df = trade_df[trade_df['CTY_CODE'] != '-'].copy()
    trade_df = trade_df.merge(shares, left_on=['I_COMMODITY'], right_on=['HTS'], how='left', validate='m:1')

    trade_df['USMCA_Utilization_Rate_Canada'] = trade_df['USMCA_Utilization_Rate_Canada'].fillna(0)
    trade_df['USMCA_Utilization_Rate_Mexico'] = trade_df['USMCA_Utilization_Rate_Mexico'].fillna(0)
    trade_df['USMCA_Duty_Share_Canada'] = trade_df['USMCA_Duty_Share_Canada'].fillna(0)
    trade_df['USMCA_Duty_Share_Mexico'] = trade_df['USMCA_Duty_Share_Mexico'].fillna(0)

    for cty in ['1220', '2010']:
         new_rows = trade_df[trade_df['CTY_CODE'] == cty].copy()
         
         new_rows['CON_VAL_YR'] = new_rows['CON_VAL_YR'] * new_rows['USMCA_Utilization_Rate_Canada'] if cty == '1220' else new_rows['CON_VAL_YR']
         new_rows['CON_VAL_YR'] = new_rows['CON_VAL_YR'] * new_rows['USMCA_Utilization_Rate_Mexico'] if cty == '2010' else new_rows['CON_VAL_YR']
         new_rows['CAL_DUT_YR'] = new_rows['CAL_DUT_YR'] * new_rows['USMCA_Duty_Share_Canada'] if cty == '1220' else new_rows['CAL_DUT_YR']
         new_rows['CAL_DUT_YR'] = new_rows['CAL_DUT_YR'] * new_rows['USMCA_Duty_Share_Mexico'] if cty == '2010' else new_rows['CAL_DUT_YR']
         
         new_rows['CAL_DUT_YR'] = new_rows['CAL_DUT_YR'].fillna(0)
         new_rows['CON_VAL_YR'] = new_rows['CON_VAL_YR'].fillna(0)
         
         new_rows['CTY_CODE'] = str(int(cty) + 1)
         trade_df = pd.concat([trade_df, new_rows], ignore_index=True)
                                                   
    trade_df.loc[trade_df['CTY_CODE'] == '1220', 'CON_VAL_YR'] = (
        trade_df.loc[trade_df['CTY_CODE'] == '1220', 'CON_VAL_YR'] * (1 - trade_df.loc[trade_df['CTY_CODE'] == '1220', 'USMCA_Utilization_Rate_Canada']))

    trade_df.loc[trade_df['CTY_CODE'] == '2010', 'CON_VAL_YR'] = (
        trade_df.loc[trade_df['CTY_CODE'] == '2010', 'CON_VAL_YR'] * (1 - trade_df.loc[trade_df['CTY_CODE'] == '2010', 'USMCA_Utilization_Rate_Mexico']))

    trade_df.loc[trade_df['CTY_CODE'] == '1220', 'CAL_DUT_YR'] = (
        trade_df.loc[trade_df['CTY_CODE'] == '1220', 'CAL_DUT_YR'] * (1 - trade_df.loc[trade_df['CTY_CODE'] == '1220', 'USMCA_Duty_Share_Canada']))

    trade_df.loc[trade_df['CTY_CODE'] == '2010', 'CAL_DUT_YR'] = (
        trade_df.loc[trade_df['CTY_CODE'] == '2010', 'CAL_DUT_YR'] * (1 - trade_df.loc[trade_df['CTY_CODE'] == '2010', 'USMCA_Duty_Share_Mexico']))                                            

    trade_df = trade_df.drop(columns=['USMCA_Value_Mexico','HTS', 'USMCA_Utilization_Rate_Canada', 'HTS',
       'Non_USMCA_Duties_Canada', 'Non_USMCA_Duties_Mexico',
       'Non_USMCA_Value_Canada', 'Non_USMCA_Value_Mexico',
       'USMCA_Duties_Canada', 'USMCA_Duties_Mexico', 'USMCA_Duty_Share_Canada',
       'USMCA_Duty_Share_Mexico', 'USMCA_Utilization_Rate_Canada',
       'USMCA_Utilization_Rate_Mexico', 'USMCA_Value_Canada'])

    return trade_df