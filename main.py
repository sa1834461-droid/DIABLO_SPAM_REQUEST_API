import requests
import json
import threading
import time
from flask import Flask, request, jsonify
from byte import Encrypt_ID, encrypt_api

# Owner: @senkucodex
# modified By : @BLACK666FF
# Now converted to Flask API for Vercel by Assistant
# Added count parameter to specify number of accounts to use

app = Flask(__name__)

def load_accounts():
    try:
        with open("account_BD.json", "r") as file:
            accounts = json.load(file)
        return accounts
    except Exception as e:
        print(f"Error loading accounts: {e}")
        return []

def get_token(uid, password, retries=3):
    """Fetch JWT token from the new API endpoint with retries."""
    url = f"https://rizerxguestaccountacceee.vercel.app//rizer?uid={uid}&password={password}"
    for attempt in range(retries):
        try:
            response = requests.get(url, timeout=15)
            data = response.json()
            token = data.get('jwt_token')  # changed from 'token' to 'jwt_token'
            if token:
                return token
            else:
                print(f"Warning: No jwt_token in response for UID {uid}: {data}")
                return None
        except Exception as e:
            print(f"Error getting token for UID {uid} (attempt {attempt+1}/{retries}): {e}")
            if attempt < retries - 1:
                time.sleep(2)  # wait before retry
            else:
                return None

def send_friend_request(target_uid, token, results, account_uid):
    try:
        encrypted_id = Encrypt_ID(target_uid)
        payload = f"08a7c4839f1e10{encrypted_id}1801"
        encrypted_payload = encrypt_api(payload)

        url = "https://clientbp.ggblueshark.com/RequestAddingFriend"
        headers = {
            "Expect": "100-continue",
            "Authorization": f"Bearer {token}",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB52",
            "Content-Type": "application/x-www-form-urlencoded",
            "Content-Length": "16",
            "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 9; SM-N975F Build/PI)",
            "Host": "clientbp.ggblueshark.com",
            "Connection": "close",
            "Accept-Encoding": "gzip, deflate, br"
        }

        response = requests.post(url, headers=headers, data=bytes.fromhex(encrypted_payload))

        if response.status_code == 200:
            print(f"✓ Success from UID: {account_uid}")
            results["success"] += 1
        else:
            print(f"✗ Failed from UID: {account_uid} - Status: {response.status_code} : {response.content}")
            results["failed"] += 1
            
    except Exception as e:
        print(f"✗ Error from UID: {account_uid} - {e}")
        results["failed"] += 1

def process_account(account, target_uid, results, delay=0):
    if delay > 0:
        time.sleep(delay)
    
    uid = account["uid"]
    password = account["password"]
    
    print(f"Processing account UID: {uid}")
    
    token = get_token(uid, password)
    
    if token:
        send_friend_request(target_uid, token, results, uid)
    else:
        print(f"✗ Failed to get token for UID: {uid}")
        results["failed"] += 1

def spam_friend_requests(target_uid, count=None):
    accounts = load_accounts()
    if not accounts:
        return {"error": "No accounts found in account_BD.json"}, 404

    # যদি count দেওয়া থাকে এবং তা অ্যাকাউন্ট সংখ্যার চেয়ে কম হয়, তাহলে শুধু প্রথম count টি ব্যবহার করব
    if count is not None:
        if count <= 0:
            return {"error": "Count must be a positive integer"}, 400
        if count > len(accounts):
            count = len(accounts)   # সর্বোচ্চ যতগুলো আছে
        accounts_to_use = accounts[:count]
    else:
        accounts_to_use = accounts
        count = len(accounts)

    results = {"success": 0, "failed": 0}
    
    # Using multithreading as in the original script
    threads = []
    thread_delay = 0.1  
    
    for i, account in enumerate(accounts_to_use):
        thread = threading.Thread(
            target=process_account,
            args=(account, target_uid, results, i * thread_delay)
        )
        threads.append(thread)
        thread.start()
    
    for thread in threads:
        thread.join()
    
    return {
        "total_accounts_available": len(accounts),
        "accounts_used": len(accounts_to_use),
        "successful_requests": results["success"],
        "failed_requests": results["failed"]
    }

@app.route('/rizer', methods=['GET'])
def rizer():
    # Expecting query parameters: ?spam&uid=123456&count=10
    target_uid = request.args.get('uid')
    if not target_uid:
        return jsonify({"error": "Missing 'uid' parameter"}), 400
    
    # count প্যারামিটার পড়ি (যদি না থাকে তাহলে None)
    count_param = request.args.get('count')
    count = None
    if count_param is not None:
        try:
            count = int(count_param)
        except ValueError:
            return jsonify({"error": "Count must be an integer"}), 400

    result = spam_friend_requests(target_uid, count)
    
    if isinstance(result, tuple) and result[1] == 404:
        return jsonify(result[0]), 404
    
    return jsonify(result)

if __name__ == "__main__":
    # For local testing: bind to 0.0.0.0:5000 as requested
    app.run(host="0.0.0.0", port=5000, debug=False)