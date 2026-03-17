from flask import Flask, render_template, request
import pandas as pd
import numpy as np
import os

app = Flask(__name__)

# --- CONFIGURATION ---
# Pointing to your new combined and cleaned dataset
COMBINED_KEAM_FILE = 'KEAM_Combined_Allotment_2025.csv'
MCA_FILE = 'MCA_FINAL_DB_READY_2025.csv'

# Standard KEAM categories used for columns
rank_cols = ['SM', 'EZ', 'MU', 'LA', 'DV', 'VK', 'BH', 'BX', 'KN', 'KU', 'SC', 'ST', 'EW']

# --- 1. UNIFIED CLASSIFICATION & DISTRICT LOGIC ---
# --- 1. UNIFIED CLASSIFICATION & DISTRICT LOGIC ---
def classify_college(row):
    name = str(row['College_Name']).lower().strip()
    
    # Upgraded with KEAM 3-letter codes for all major Govt/Aided colleges
    govt_keywords = ['government', 'govt.', 'govt ', 'sreekaryam', 'ramavarmapuram', 'barton hill', 'painavu', 'kariavattom', 'university college', 'college of engineering trivandrum', 'tve-', 'idk-', 'pkd-', 'wyd-', 'knr-', 'kke-', 'tcr-', 'trv-', 'kte-', 'kct-']
    aided_keywords = ['aided', 'tkm college', 'mar athanasius', 'nss college', 'mahatma gandhi college', 'mac-', 'nss-', 'tkm-']
    cost_sharing_keywords = ['vadakara', 'cherthala', 'poonjar', 'chengannur', 'thalassery', 'kidangoor', 'perumon', 'pathanapuram', 'aranmula', 'kallooppara', 'trikaripur', 'munnar', 'pala', 'attingal', 'karunagappally', 'punnapra', 'sct-']

    c_type = 'Self-Financing'
    if any(k in name for k in govt_keywords): c_type = 'Government'
    elif any(k in name for k in aided_keywords): c_type = 'Aided'
    elif any(k in name for k in cost_sharing_keywords): c_type = 'Govt. Cost-Sharing'

    # Upgraded with explicit district names and 3-letter KEAM codes
    districts_map = {
        'Thiruvananthapuram': ['thiruvananthapuram', 'trivandrum', 'tve-', 'sct-', 'trv-', 'sreekaryam', 'barton hill', 'pappanamcode', 'poojappura', 'kariavattom', 'attingal', 'muttathara', 'mar baselios college of', 'marian engineering', 'mohandas', 'rajadhani', 'ace', 'john cox', 'st. thomas', 'trinity', 'muslim association', 'p a aziz', 'koonambaikulathamma', 'chmm', 'college of engineering trivandrum', 'lourdes matha'],
        'Ernakulam': ['ernakulam', 'mac-', 'kothamangalam', 'rajagiri', 'fisat', 'mits', 'scms', 'viswajyothi', 'adi shankara', 'toc h', 'aisat', 'gurukulam', 'ilahia', 'k m e a', 'kmea', 'indira gandhi', 'jai bharath', 'mes college of engineering and technology', 'mes-advanced', 'mgm', 'visat', 'madeit', 'model engineering', 'de paul', 'kmm college', 'mbits', 'nirmala college muvattupuzha', 'sciences edappally', 'sree narayana gurukulam', 'union christian', 'federal institute', 'marian academy', 'muthoot'],
        'Thrissur': ['thrissur', 'tcr-', 'ramavarmapuram', 'mannuthy', 'vidya', 'jyothi engineering', 'sahrdaya', 'christ', 'universal', 'thejus', 'i e s', 'holy grace', 'malabar', 'royal', 'nirmala college of engineering', 'iccs', 'government engineering college thrissur', 'nehru college'],
        'Kollam': ['kollam', 'tkm-', 't k m', 'kottarakkara', 'karunagappally', 'perumon', 'pathanapuram', 'ukf', 'younus', 'baselios mathews', 'bishop jerome', 'ayur', 'mar thoma institute'],
        'Kottayam': ['kottayam', 'kte-', 'rit', 'saintgits', 'amal jyothi', 'palai', 'mangalam', 'kidangoor', 'poonjar', 'kottayam institute', 'gregorian', 'toms', 'kristu jyoti', 'rajiv gandhi institute', 'sciences pullarikkunnu', 'st joseph'],
        'Palakkad': ['palakkad', 'pkd-', 'nss-', 'n s s', 'sreekrishnapuram', 'ahalia', 'jawaharlal', 'sreepathy', 'al-ameen'],
        'Kozhikode': ['kozhikode', 'kozhikkode', 'kke-', 'mukkam', 'vadakara', 'kmct', 'm-dit', 'awh'],
        'Kannur': ['kannur', 'knr-', 'thalassery', 'vimal jyothi', 'payyanur', 'sree narayana guru', 'chinmaya'],
        'Alappuzha': ['alappuzha', 'cherthala', 'chengannur', 'punnapra', 'sree buddha', 'mavelikkara', 'kvm'],
        'Pathanamthitta': ['pathanamthitta', 'adoor', 'aranmula', 'kallooppara', 'mount zion', 'abr college', 'macfast', 'mar athanasios', 'sree narayana institute of technology', 'musaliar'],
        'Malappuram': ['malappuram', 'kct-', 'tavanur', 'kuttippuram', 'perinthalmanna', 'eranad', 'veda vyasa', 'mea engineering'],
        'Idukki': ['idukki', 'idk-', 'munnar', 'al-azhar', 'mar baselios christian', 'santhigiri'],
        'Kasaragod': ['kasaragod', 'kasargod', 'trikaripur', 'lbs college', 'kuniya'],
        'Wayanad': ['wayanad', 'wyd-']
    }

    found_dist = 'Other'
    for dist, keywords in districts_map.items():
        if any(key in name for key in keywords):
            found_dist = dist
            break
            
    return pd.Series([c_type, found_dist])
# def classify_college(row):
#     name = str(row['College_Name']).lower().strip()
    
#     govt_keywords = ['government', 'govt.', 'govt ', 'sreekaryam', 'ramavarmapuram', 'barton hill', 'painavu', 'kariavattom', 'university college', 'college of engineering trivandrum']
#     aided_keywords = ['aided', 'tkm college', 'mar athanasius', 'nss college', 'mahatma gandhi college']
#     cost_sharing_keywords = ['vadakara', 'cherthala', 'poonjar', 'chengannur', 'thalassery', 'kidangoor', 'perumon', 'pathanapuram', 'aranmula', 'kallooppara', 'trikaripur', 'munnar', 'pala', 'attingal', 'karunagappally', 'punnapra']

#     c_type = 'Self-Financing'
#     if any(k in name for k in govt_keywords): c_type = 'Government'
#     elif any(k in name for k in aided_keywords): c_type = 'Aided'
#     elif any(k in name for k in cost_sharing_keywords): c_type = 'Govt. Cost-Sharing'

#     districts_map = {
#         'Thiruvananthapuram': ['sreekaryam', 'barton hill', 'pappanamcode', 'poojappura', 'kariavattom', 'attingal', 'muttathara', 'mar baselios college of', 'marian engineering', 'mohandas', 'rajadhani', 'ace', 'john cox', 'st. thomas', 'trinity', 'muslim association', 'p a aziz', 'koonambaikulathamma', 'chmm', 'college of engineering trivandrum', 'lourdes matha'],
#         'Ernakulam': ['kothamangalam', 'rajagiri', 'fisat', 'mits', 'scms', 'viswajyothi', 'adi shankara', 'toc h', 'aisat', 'gurukulam', 'ilahia', 'k m e a', 'kmea', 'indira gandhi', 'jai bharath', 'mes college of engineering and technology', 'mes-advanced', 'mgm', 'visat', 'madeit', 'model engineering', 'de paul', 'kmm college', 'mbits', 'nirmala college muvattupuzha', 'sciences edappally', 'sree narayana gurukulam', 'union christian', 'federal institute', 'marian academy', 'muthoot'],
#         'Thrissur': ['ramavarmapuram', 'mannuthy', 'vidya', 'jyothi engineering', 'sahrdaya', 'christ', 'universal', 'thejus', 'i e s', 'holy grace', 'malabar', 'royal', 'nirmala college of engineering', 'iccs', 'government engineering college thrissur', 'nehru college'],
#         'Kollam': ['t k m', 'tkm', 'kottarakkara', 'karunagappally', 'perumon', 'pathanapuram', 'ukf', 'younus', 'baselios mathews', 'bishop jerome', 'ayur', 'mar thoma institute'],
#         'Kottayam': ['rit', 'saintgits', 'amal jyothi', 'palai', 'mangalam', 'kidangoor', 'poonjar', 'kottayam institute', 'gregorian', 'toms', 'kristu jyoti', 'rajiv gandhi institute', 'sciences pullarikkunnu', 'st joseph'],
#         'Palakkad': ['n s s', 'sreekrishnapuram', 'ahalia', 'jawaharlal', 'sreepathy', 'al-ameen'],
#         'Kozhikode': ['mukkam', 'vadakara', 'kmct', 'm-dit', 'awh'],
#         'Kannur': ['thalassery', 'vimal jyothi', 'payyanur', 'sree narayana guru', 'chinmaya'],
#         'Alappuzha': ['cherthala', 'chengannur', 'punnapra', 'sree buddha', 'mavelikkara', 'kvm'],
#         'Pathanamthitta': ['adoor', 'aranmula', 'kallooppara', 'mount zion', 'abr college', 'macfast', 'mar athanasios', 'sree narayana institute of technology', 'musaliar'],
#         'Malappuram': ['tavanur', 'kuttippuram', 'perinthalmanna', 'eranad', 'veda vyasa', 'mea engineering'],
#         'Idukki': ['munnar', 'al-azhar', 'mar baselios christian', 'santhigiri'],
#         'Kasaragod': ['trikaripur', 'lbs college', 'kuniya'],
#         'Wayanad': ['wayanad']
#     }

#     found_dist = 'Other'
#     for dist, keywords in districts_map.items():
#         if any(key in name for key in keywords):
#             found_dist = dist
#             break
            
#     return pd.Series([c_type, found_dist])

# --- 2. UPDATED LOADER FOR THE COMBINED KEAM DATA ---
def load_keam_data(file_path):
    if not os.path.exists(file_path):
        print(f"File {file_path} not found")
        return pd.DataFrame()
    try:
        df = pd.read_csv(file_path)
        
        # Cleanup Rank
        df['Rank'] = pd.to_numeric(df['Rank'], errors='coerce')
        df = df.dropna(subset=['Rank'])

        # Pivot logic: In your combined file, the 'Allotment_Quota' column contains categories like SM, EZ, etc.
        # We find the Max Rank (Last Rank) for each College and Branch
        pivot_df = df.pivot_table(
            index=['College', 'Course'],
            columns='Allotment_Quota',
            values='Rank',
            aggfunc='max'
        ).reset_index()

        # Rename to match predictor's internal variable names
        pivot_df.rename(columns={'College': 'College_Name', 'Course': 'Branch'}, inplace=True)

        # Ensure all standard rank columns exist even if they aren't in the CSV
        for col in rank_cols:
            if col not in pivot_df.columns:
                pivot_df[col] = 0
            else:
                pivot_df[col] = pivot_df[col].fillna(0).astype(int)

        # Apply District/Type classification
        if not pivot_df.empty:
            pivot_df[['Type', 'District']] = pivot_df.apply(classify_college, axis=1)

        return pivot_df
    except Exception as e:
        print(f"Error loading KEAM data: {e}")
        return pd.DataFrame()

# --- 3. LOADER FOR MCA ---
def load_mca_data(file_path):
    if not os.path.exists(file_path):
        return pd.DataFrame()
    try:
        df = pd.read_csv(file_path, on_bad_lines='skip')
        if 'Quota' in df.columns and 'Rank' in df.columns and 'College' in df.columns:
            df['Rank'] = pd.to_numeric(df['Rank'], errors='coerce').fillna(0)
            pivot_df = df.pivot_table(index='College', columns='Quota', values='Rank', aggfunc='max').reset_index()
            pivot_df.rename(columns={'College': 'College_Name'}, inplace=True)
            pivot_df['Branch'] = 'MCA (General)'
            pivot_df = pivot_df.fillna(0)
            pivot_df[['Type', 'District']] = pivot_df.apply(classify_college, axis=1)
            return pivot_df
    except:
        return pd.DataFrame()

# --- INITIALIZATION ---
# Load the combined data at startup
df_full = load_keam_data(COMBINED_KEAM_FILE)
df_mca = load_mca_data(MCA_FILE)

if df_mca.empty: 
    df_mca = pd.DataFrame(columns=['College_Name', 'Branch', 'Type', 'District'] + rank_cols)

@app.route('/')
def home():
    branches, districts, types = [], [], []
    if not df_full.empty:
        branches = sorted(df_full['Branch'].dropna().unique())
        districts = sorted([d for d in df_full['District'].dropna().unique() if d != 'Other'])
        types = sorted(df_full['Type'].dropna().unique())
    return render_template('index.html', branches=branches, districts=districts, types=types, categories=rank_cols)

@app.route('/predict', methods=['POST'])
def predict():
    exam_type = request.form.get('exam_type')
    try: user_rank = int(request.form.get('rank', 0))
    except: user_rank = 0
    user_cat = request.form.get('category')
    user_branch = request.form.get('branch')
    filter_dist = request.form.get('district')
    filter_type = request.form.get('type')

    active_df = df_mca if exam_type == 'LBS_MCA' else df_full

    if user_cat not in active_df.columns:
        return render_template('results.html', colleges=[], error=f"Category '{user_cat}' not found.")

    if exam_type == 'LBS_MCA':
        mask = (active_df[user_cat] > 0)
        display_branch = "MCA (General)"
    else:
        mask = (active_df['Branch'] == user_branch) & (active_df[user_cat] > 0)
        display_branch = user_branch

    # Apply Filters
    if filter_dist and filter_dist != 'All':
        mask = mask & (active_df['District'] == filter_dist)
    if filter_type and filter_type != 'All':
        mask = mask & (active_df['Type'] == filter_type)

    results = active_df[mask].copy()

    def calculate_chance(cutoff, rank):
        if cutoff == 0: return 0
        ratio = (cutoff - rank) / cutoff
        if ratio >= 0:
            prob = 85 + (ratio * (14.9 / 0.20))
            return round(min(99.9, prob), 1)
        if ratio < 0 and ratio >= -0.15:
            prob = 85 + (ratio * (75 / 0.15))
            return round(max(0, prob), 1)
        return 0

    if not results.empty:
        results['probability'] = results[user_cat].apply(lambda x: calculate_chance(x, user_rank))
        results = results.sort_values(by=[user_cat], ascending=[True])
        
    districts = sorted([d for d in active_df['District'].dropna().unique() if d != 'Other']) if not active_df.empty else []
    types = sorted(active_df['Type'].dropna().unique()) if not active_df.empty else []

    return render_template('results.html', 
                            colleges=results.to_dict('records'), 
                            rank=user_rank, 
                            cat=user_cat, 
                            branch=display_branch,
                            exam_type=exam_type,
                            districts=districts,
                            types=types,
                            selected_district=filter_dist,
                            selected_type=filter_type)

if __name__ == '__main__':
    app.run(debug=True, port=5001)


# from flask import Flask, render_template, request
# import pandas as pd
# import numpy as np
# import os

# app = Flask(__name__)

# # --- CONFIGURATION ---
# RAW_KEAM_FILE = 'KEAM_Last_Rank_2025.csv'
# MCA_FILE = 'MCA_FINAL_DB_READY_2025.csv'
# STRAY_FILE = 'KEAM_Stray_Allotment_2025.csv'
# rank_cols = ['SM', 'EZ', 'MU', 'LA', 'DV', 'VK', 'BH', 'BX', 'KN', 'KU', 'SC', 'ST', 'EW']

# # --- 1. UNIFIED CLASSIFICATION & DISTRICT LOGIC ---
# def classify_college(row):
#     name = str(row['College_Name']).lower().strip()
    
#     govt_keywords = ['government', 'govt.', 'govt ', 'sreekaryam', 'ramavarmapuram', 'barton hill', 'painavu', 'kariavattom', 'university college', 'college of engineering trivandrum']
#     aided_keywords = ['aided', 'tkm college', 'mar athanasius', 'nss college', 'mahatma gandhi college']
#     cost_sharing_keywords = ['vadakara', 'cherthala', 'poonjar', 'chengannur', 'thalassery', 'kidangoor', 'perumon', 'pathanapuram', 'aranmula', 'kallooppara', 'trikaripur', 'munnar', 'pala', 'attingal', 'karunagappally', 'punnapra']

#     c_type = 'Self-Financing'
#     if any(k in name for k in govt_keywords): c_type = 'Government'
#     elif any(k in name for k in aided_keywords): c_type = 'Aided'
#     elif any(k in name for k in cost_sharing_keywords): c_type = 'Govt. Cost-Sharing'

#     districts_map = {
#         'Thiruvananthapuram': ['sreekaryam', 'barton hill', 'pappanamcode', 'poojappura', 'kariavattom', 'attingal', 'muttathara', 'mar baselios college of', 'marian engineering', 'mohandas', 'rajadhani', 'ace', 'john cox', 'st. thomas', 'trinity', 'muslim association', 'p a aziz', 'koonambaikulathamma', 'chmm', 'college of engineering trivandrum', 'lourdes matha'],
#         'Ernakulam': ['kothamangalam', 'rajagiri', 'fisat', 'mits', 'scms', 'viswajyothi', 'adi shankara', 'toc h', 'aisat', 'gurukulam', 'ilahia', 'k m e a', 'kmea', 'indira gandhi', 'jai bharath', 'mes college of engineering and technology', 'mes-advanced', 'mgm', 'visat', 'madeit', 'model engineering', 'de paul', 'kmm college', 'mbits', 'nirmala college muvattupuzha', 'sciences edappally', 'sree narayana gurukulam', 'union christian', 'federal institute', 'marian academy'],
#         'Thrissur': ['ramavarmapuram', 'mannuthy', 'vidya', 'jyothi engineering', 'sahrdaya', 'christ', 'universal', 'thejus', 'i e s', 'holy grace', 'malabar', 'royal', 'nirmala college of engineering', 'iccs', 'government engineering college thrissur', 'nehru college'],
#         'Kollam': ['t k m', 'tkm', 'kottarakkara', 'karunagappally', 'perumon', 'pathanapuram', 'ukf', 'younus', 'baselios mathews', 'bishop jerome', 'ayur', 'mar thoma institute'],
#         'Kottayam': ['rit', 'saintgits', 'amal jyothi', 'palai', 'mangalam', 'kidangoor', 'poonjar', 'kottayam institute', 'gregorian', 'toms', 'kristu jyoti', 'rajiv gandhi institute', 'sciences pullarikkunnu', 'st joseph'],
#         'Palakkad': ['n s s', 'sreekrishnapuram', 'ahalia', 'jawaharlal', 'sreepathy', 'al-ameen'],
#         'Kozhikode': ['mukkam', 'vadakara', 'kmct', 'm-dit', 'awh'],
#         'Kannur': ['thalassery', 'vimal jyothi', 'payyanur', 'sree narayana guru', 'chinmaya'],
#         'Alappuzha': ['cherthala', 'chengannur', 'punnapra', 'sree buddha', 'mavelikkara', 'kvm'],
#         'Pathanamthitta': ['adoor', 'aranmula', 'kallooppara', 'mount zion', 'abr college', 'macfast', 'mar athanasios', 'sree narayana institute of technology', 'musaliar'],
#         'Malappuram': ['tavanur', 'kuttippuram', 'perinthalmanna', 'eranad', 'veda vyasa', 'mea engineering'],
#         'Idukki': ['munnar', 'al-azhar', 'mar baselios christian', 'santhigiri'],
#         'Kasaragod': ['trikaripur', 'lbs college', 'kuniya'],
#         'Wayanad': ['wayanad']
#     }

#     found_dist = 'Other'
#     for dist, keywords in districts_map.items():
#         if any(key in name for key in keywords):
#             found_dist = dist
#             break
            
#     return pd.Series([c_type, found_dist])

# # --- 2. LIGHTWEIGHT LOADER FOR KEAM LAST RANK CSV (Backup) ---
# def load_keam_data(file_path):
#     if not os.path.exists(file_path):
#         print(f"File {file_path} not found")
#         return pd.DataFrame()
#     try:
#         df = pd.read_csv(file_path)
        
#         for col in rank_cols:
#             if col not in df.columns:
#                 df[col] = 0
#             else:
#                 df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)

#         if not df.empty:
#             df[['Type', 'District']] = df.apply(classify_college, axis=1)

#         return df
#     except Exception as e:
#         print(f"Error loading KEAM data: {e}")
#         return pd.DataFrame()

# # --- 3. LOADER FOR MCA ---
# def load_mca_data(file_path):
#     if not os.path.exists(file_path):
#         return pd.DataFrame()
#     try:
#         df = pd.read_csv(file_path, on_bad_lines='skip')
#         if 'Quota' in df.columns and 'Rank' in df.columns and 'College' in df.columns:
#             df['Rank'] = pd.to_numeric(df['Rank'], errors='coerce').fillna(0)
#             pivot_df = df.pivot_table(index='College', columns='Quota', values='Rank', aggfunc='max').reset_index()
#             pivot_df.rename(columns={'College': 'College_Name'}, inplace=True)
#             pivot_df['Branch'] = 'MCA (General)'
#             pivot_df = pivot_df.fillna(0)
#             pivot_df[['Type', 'District']] = pivot_df.apply(classify_college, axis=1)
#             return pivot_df
#     except:
#         return pd.DataFrame()

# # --- 4. LOADER FOR STRAY VACANCY DATA ---
# def load_stray_data(file_path):
#     if not os.path.exists(file_path):
#         print(f"File {file_path} not found")
#         return pd.DataFrame()
#     try:
#         df = pd.read_csv(file_path)
        
#         # Ensure Rank is numeric and drop any invalid rows
#         df['Rank'] = pd.to_numeric(df['Rank'], errors='coerce')
#         df = df.dropna(subset=['Rank'])
        
#         # Pivot to find the Last Rank (Cutoff) for each category
#         pivot_df = df.pivot_table(
#             index=['College', 'Course'],
#             columns='Allotted_Category',
#             values='Rank',
#             aggfunc='max'
#         ).reset_index()

#         # Rename to match the predictor's standard format
#         pivot_df.rename(columns={'College': 'College_Name', 'Course': 'Branch'}, inplace=True)

#         # Ensure all standard rank columns exist
#         for col in rank_cols:
#             if col not in pivot_df.columns:
#                 pivot_df[col] = 0
#             else:
#                 pivot_df[col] = pivot_df[col].fillna(0).astype(int)

#         # Apply classification logic
#         if not pivot_df.empty:
#             pivot_df[['Type', 'District']] = pivot_df.apply(classify_college, axis=1)

#         return pivot_df
#     except Exception as e:
#         print(f"Error loading Stray data: {e}")
#         return pd.DataFrame()

# # --- INITIALIZATION ---
# # Using the new Stray Vacancy Data for the B.Tech predictions
# df_full = load_stray_data(STRAY_FILE)
# df_mca = load_mca_data(MCA_FILE)

# if df_mca.empty: 
#     df_mca = pd.DataFrame(columns=['College_Name', 'Branch', 'Type', 'District'] + rank_cols)

# @app.route('/')
# def home():
#     branches, districts, types = [], [], []
#     if not df_full.empty:
#         branches = sorted(df_full['Branch'].dropna().unique())
#         districts = sorted([d for d in df_full['District'].dropna().unique() if d != 'Other'])
#         types = sorted(df_full['Type'].dropna().unique())
#     return render_template('index.html', branches=branches, districts=districts, types=types, categories=rank_cols)

# @app.route('/predict', methods=['POST'])
# def predict():
#     exam_type = request.form.get('exam_type')
#     try: user_rank = int(request.form.get('rank', 0))
#     except: user_rank = 0
#     user_cat = request.form.get('category')
#     user_branch = request.form.get('branch')
#     filter_dist = request.form.get('district')
#     filter_type = request.form.get('type')

#     active_df = df_mca if exam_type == 'LBS_MCA' else df_full

#     if user_cat not in active_df.columns:
#         return render_template('results.html', colleges=[], error=f"Category '{user_cat}' not found.")

#     if exam_type == 'LBS_MCA':
#         mask = (active_df[user_cat] > 0)
#         display_branch = "MCA (General)"
#     else:
#         mask = (active_df['Branch'] == user_branch) & (active_df[user_cat] > 0)
#         display_branch = user_branch

#     # Apply Filters if they exist
#     if filter_dist and filter_dist != 'All':
#         mask = mask & (active_df['District'] == filter_dist)
#     if filter_type and filter_type != 'All':
#         mask = mask & (active_df['Type'] == filter_type)

#     results = active_df[mask].copy()

#     def calculate_chance(cutoff, rank):
#         if cutoff == 0: return 0
#         ratio = (cutoff - rank) / cutoff
#         if ratio >= 0:
#             prob = 85 + (ratio * (14.9 / 0.20))
#             return round(min(99.9, prob), 1)
#         if ratio < 0 and ratio >= -0.15:
#             prob = 85 + (ratio * (75 / 0.15))
#             return round(max(0, prob), 1)
#         return 0

#     if not results.empty:
#         results['probability'] = results[user_cat].apply(lambda x: calculate_chance(x, user_rank))
#         results = results.sort_values(by=[user_cat], ascending=[True])
        
#     districts = sorted([d for d in active_df['District'].dropna().unique() if d != 'Other']) if not active_df.empty else []
#     types = sorted(active_df['Type'].dropna().unique()) if not active_df.empty else []

#     return render_template('results.html', 
#                            colleges=results.to_dict('records'), 
#                            rank=user_rank, 
#                            cat=user_cat, 
#                            branch=display_branch,
#                            exam_type=exam_type,
#                            districts=districts,
#                            types=types,
#                            selected_district=filter_dist,
#                            selected_type=filter_type)

# if __name__ == '__main__':
#     app.run(debug=True, port=5001)


