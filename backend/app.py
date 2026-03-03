import time
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)
# Enable CORS for frontend running on a different port or index.html opened directly
CORS(app)

@app.route('/api/bills/calculate', methods=['POST'])
def calculate_bills():
    data = request.json
    ref_ids = data.get('ref_ids', [])
    
    results = []
    
    for index, refno in enumerate(ref_ids):
        refno = refno.strip()
        if not refno:
            continue
            
        print(f"[{index + 1}/{len(ref_ids)}] Processing: {refno}")
        
        session = requests.Session()
        url_get = f"https://bill.pitc.com.pk/mepcobill/general?refno={refno}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
        }
        
        try:
            # 1. GET request to capture session cookies & tokens
            res_get = session.get(url_get, headers=headers, timeout=15)
            soup = BeautifulSoup(res_get.text, 'html.parser')
            
            # 2. Extract ASP.NET variables
            viewstate = soup.find('input', id='__VIEWSTATE')
            viewstategenerator = soup.find('input', id='__VIEWSTATEGENERATOR')
            eventvalidation = soup.find('input', id='__EVENTVALIDATION')
            reqver_token = soup.find('input', attrs={'name': '__RequestVerificationToken'})
            
            payload = {
                '__VIEWSTATE': viewstate['value'] if viewstate else '',
                '__VIEWSTATEGENERATOR': viewstategenerator['value'] if viewstategenerator else '',
                '__EVENTVALIDATION': eventvalidation['value'] if eventvalidation else '',
                'rbSearchByList': 'refno',
                'searchTextBox': refno,
                'ruCodeTextBox': '',
                'btnSearch': 'Search'
            }
            if reqver_token:
                payload['__RequestVerificationToken'] = reqver_token['value']
            
            # 3. POST request
            url_post = "https://bill.pitc.com.pk/mepcobill"
            res_post = session.post(url_post, data=payload, headers=headers, timeout=15)
            final_html = res_post.text
            
            # 4. Check if iframe handles the bill display
            soup_post = BeautifulSoup(final_html, 'html.parser')
            iframe = soup_post.find('iframe')
            if iframe and iframe.has_attr('src'):
                iframe_src = iframe['src']
                if not iframe_src.startswith('http'):
                    iframe_src = "https://bill.pitc.com.pk" + (iframe_src if iframe_src.startswith('/') else '/' + iframe_src)
                
                iframe_res = session.get(iframe_src, headers=headers, timeout=15)
                final_html = iframe_res.text
                
            # Data Extraction
            soup_clean = BeautifulSoup(final_html, 'html.parser')
            clean_text = soup_clean.get_text(separator=' ', strip=True)
            
            # Check for error states
            if "Website Under Maintenance" in clean_text or "Under Maintenance" in clean_text:
                results.append({"ref_id": refno, "name": "N/A", "amount": "Under Maintenance", "status": "error"})
                time.sleep(0.6)
                continue
            if "iven Ref" in clean_text and "invalid" in clean_text.lower():
                results.append({"ref_id": refno, "name": "N/A", "amount": "Not Found / Invalid", "status": "error"})
                time.sleep(0.6)
                continue

            # Extract Name
            name = "Unknown"
            for span in soup_clean.find_all('span'):
                if span.text and 'NAME & ADDRESS' in span.text.upper():
                    parent_p = span.find_parent('p')
                    if parent_p:
                        lines = [s.strip() for s in parent_p.stripped_strings if s.strip()]
                        if len(lines) > 1:
                            name = lines[1]
                        break
            
            # Extract Amount
            amount = None
            amount_match = re.search(r'PAYABLE WITHIN DUE DATE\s*([\d,]+)', clean_text, re.IGNORECASE)
            if amount_match:
                amount_str = amount_match.group(1).replace(',', '').strip()
                try:
                    amount = int(amount_str)
                except ValueError:
                    amount = amount_str
            else:
                amount_match = re.search(r'Payable\s*Amount[^\d]*?([\d,]+)', clean_text, re.IGNORECASE)
                if amount_match:
                    amount_str = amount_match.group(1).replace(',', '').strip()
                    try:
                        amount = int(amount_str)
                    except ValueError:
                        amount = amount_str
            
            if amount is None:
                amount_match = re.search(r'Current\s*Bill[^a-zA-Z\d]*?([\d,]+)', clean_text, re.IGNORECASE)
                if amount_match:
                    amount_str = amount_match.group(1).replace(',', '').strip()
                    try:
                        amount = int(amount_str)
                    except ValueError:
                        amount = amount_str

            if amount is not None:
                results.append({"ref_id": refno, "name": name, "amount": amount, "status": "success"})
            else:
                results.append({"ref_id": refno, "name": name, "amount": "Not Found", "status": "error"})

        except Exception as e:
            print(f"Error processing {refno}: {str(e)}")
            results.append({"ref_id": refno, "name": "N/A", "amount": "Request Failed", "status": "error"})
            
        # Throttling
        time.sleep(0.6)
        
    return jsonify({"results": results})

if __name__ == '__main__':
    print("Starting API Server on port 5000...")
    app.run(port=5000, debug=True)
