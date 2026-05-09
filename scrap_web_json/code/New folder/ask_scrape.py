import os
import json
import requests
import re
from bs4 import BeautifulSoup, NavigableString
from urllib.parse import urljoin

# --- Configuration ---
BASE_DIR = r"C:\Users\rahat\OneDrive\Desktop\InterestingStuffs\Others\scraping_ragibBHai\New folder\New folder\ask"
IMAGE_ROOT = "extracted_images"
JSON_OUT_DIR = "output_json"
BASE_URL = "https://www.askhandicrafts.com"

# Create necessary directories
for directory in [IMAGE_ROOT, JSON_OUT_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)

# Tags to ignore completely
IGNORE_TAGS = ['app-toolbar', 'router-outlet', 'script', 'style', 'noscript', 'header', 'footer']

def clean_text(text):
    """Removes extra whitespace and newlines."""
    return re.sub(r'\s+', ' ', text).strip()

def parse_element(element, current_id=0):
    """Recursively parses HTML elements while ignoring specific tags."""
    
    # If the tag itself is in the ignore list, skip it but try to process its children
    # so we don't lose nested content if it's inside an ignored wrapper.
    if element.name in IGNORE_TAGS:
        return None

    node = {
        "id": current_id,
        "tag": element.name if element.name else "root",
        "children": []
    }

    child_id = 0
    for child in element.children:
        # 1. Process Child Tags
        if child.name:
            if child.name not in IGNORE_TAGS:
                child_node = parse_element(child, child_id)
                if child_node:
                    node["children"].append(child_node)
                    child_id += 1
        
        # 2. Process Raw Text Content
        elif isinstance(child, NavigableString):
            text_content = clean_text(str(child))
            # Ignore empty strings or single special characters
            if text_content and len(text_content) > 1:
                node["children"].append({
                    "id": child_id,
                    "tag": "text",
                    "content": text_content
                })
                child_id += 1
                
    # If a node has no children and no tag, it's useless
    if not node["children"] and not element.name:
        return None
        
    return node

def download_images(soup, folder_name):
    """Finds all images and saves them to a subfolder."""
    save_dir = os.path.join(IMAGE_ROOT, folder_name)
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    
    img_list = []
    # We also ignore images that might be inside the app-toolbar
    for toolbar in soup.find_all('app-toolbar'):
        toolbar.decompose() # Remove toolbar from search space

    for img in soup.find_all('img'):
        src = img.get('src')
        if not src: continue
        
        full_url = urljoin(BASE_URL, src)
        # Get filename without query parameters
        filename = os.path.basename(full_url.split('?')[0]) or f"img_{len(img_list)}.png"
        
        try:
            res = requests.get(full_url, timeout=5)
            if res.status_code == 200:
                with open(os.path.join(save_dir, filename), 'wb') as f:
                    f.write(res.content)
                img_list.append(filename)
        except:
            continue
    return img_list

def process_files():
    # Verify input directory exists
    if not os.path.exists(BASE_DIR):
        print(f"Error: Folder '{BASE_DIR}' not found.")
        return

    files = [f for f in os.listdir(BASE_DIR) if f.endswith('.txt')]
    
    for filename in files:
        file_path = os.path.join(BASE_DIR, filename)
        page_name = filename.replace('.txt', '')
        
        print(f"Processing: {filename}...")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
            
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Target main content container (body or app-root)
        main_container = soup.find('app-root') or soup.body or soup
        
        # Generate the nested tree
        nested_tree = parse_element(main_container)
        
        # Extract images
        images_downloaded = download_images(soup, page_name)
        
        # Prepare final object
        output_data = {
            "source_file": filename,
            "page_key": page_name,
            "images_extracted": images_downloaded,
            "structure": nested_tree
        }
        
        # Save JSON to the designated JSON folder
        json_file_path = os.path.join(JSON_OUT_DIR, f"{page_name}.json")
        with open(json_file_path, 'w', encoding='utf-8') as jf:
            json.dump(output_data, jf, indent=4, ensure_ascii=False)
            
        print(f"   -> Created {json_file_path}")

if __name__ == "__main__":
    process_files()
    print("\nAll tasks finished. Check 'output_json' and 'extracted_images' folders.")