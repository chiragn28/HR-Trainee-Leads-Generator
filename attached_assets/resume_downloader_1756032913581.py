import os
import pandas as pd
import requests
from urllib.parse import urlparse

# ==== CONFIG ====
csv_file = 'betterteam_links.csv'   # Name/path of your CSV file
column_name = 'Candidate Resume URL'   # Column with links
save_folder = 'resumes'   # Folder to save resumes
# ===============

os.makedirs(save_folder, exist_ok=True)

# Load CSV file
df = pd.read_csv(csv_file)

for idx, row in df.iterrows():
    url = str(row[column_name]).strip()
    if not url.lower().startswith('http'):
        print(f"Row {idx}: No valid URL found, skipping.")
        continue
    # Generate filename from URL (get last part of path)
    parsed = urlparse(url)
    filename = os.path.basename(parsed.path)
    if not filename:
        filename = f"resume_{idx}.pdf"
    # You may add candidate name or ID for better filenames if you like:
    # name = str(row['Candidate Name']).replace(' ', '_')
    # filename = f"{name}_{filename}"
    dest_path = os.path.join(save_folder, filename)

    try:
        print(f"Downloading {url} ...")
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        with open(dest_path, 'wb') as f:
            f.write(resp.content)
        print(f"Saved to {dest_path}.")
    except Exception as e:
        print(f"Failed to download {url}: {e}")

print("Done downloading all resumes.")
