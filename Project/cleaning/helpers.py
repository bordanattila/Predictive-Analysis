import re

# normalize mileage column
def parse_mileage(mi, df):
    '''Extract numeric km value from string
    
    Args: mileage column

    Returns: mileage_km, mileage_mi'''

    km_string = str(mi).strip().lower()
    reg_match = re.search(r'(\d+(?:\.\d+)?)', km_string)
    km_value = int(reg_match.group(1))
    # return km_value

    # rename and clean mileage column
    df['mileage_in_km'] = df['mileage'].map(parse_mileage).astype('Int64')
    parse_mileage

    # create mileage in miles column
    df['mileage_in_mi'] = (df['mileage_in_km'] * 0.6213).round().astype('Int64')

    # remove old mileage column
    df = df.drop(columns='mileage')