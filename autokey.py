from flask import Flask, request, jsonify
import requests
import re
import time
import json
import sys

app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False

# ================= ACKO API - GET CHASSIS NUMBER =================
def get_chassis_from_acko(registration_number):
    """
    Fetch chassis number from Acko API
    """
    url = "https://www.acko.com/motororchestrator/api/v2/proposals"
    
    payloads = [
        {
            "registration_number": registration_number,
            "mobile_no": "",
            "origin": "acko",
            "product": "car",
            "is_new": False
        },
        {
            "registration_number": registration_number,
            "product": "bike",
            "origin": "acko_bike",
            "is_new": False
        }
    ]
    
    headers = {
        "content-type": "application/json",
        "x-app-name": "frontend-seo",
        "x-landing-path": "/",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    for payload in payloads:
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                # Try to get chassis number
                chassis = (
                    data.get("vehicle_details", {}).get("chassis_number_unmasked") or
                    data.get("chassis_number_unmasked") or
                    None
                )
                
                # If not found, try regex on JSON string
                if not chassis:
                    text = json.dumps(data)
                    chassis_match = re.search(r'"chassis_number_unmasked"\s*:\s*"([^"]+)"', text, re.IGNORECASE)
                    chassis = chassis_match.group(1) if chassis_match else None
                
                if chassis:
                    # Get last 5 characters
                    last5 = chassis[-5:] if len(chassis) >= 5 else chassis
                    return {
                        "success": True,
                        "chassis_number": chassis,
                        "chassis_last5": last5
                    }
        except Exception as e:
            print(f"Acko API Error: {e}")
            continue
    
    return {
        "success": False,
        "error": "Could not fetch chassis number from Acko"
    }

# ================= MOBILE FETCH FUNCTION =================
def get_mobile(rc, last5):
    """
    Attempts to retrieve the registered mobile number from Vahan portal
    using the registration number and last 5 digits of chassis.
    """
    session = requests.Session()

    BASE = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9"
    }

    HP = "https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml?statecd=Mzc2MzM2MzAzNjY0MzIzODM3NjIzNjY0MzY2MjM3NDQ0Yw=="
    HB = "https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml"
    LI = "https://vahan.parivahan.gov.in/vahanservice/vahan/ui/usermgmt/login.xhtml"
    FR = "https://vahan.parivahan.gov.in/vahanservice/vahan/ui/balanceservice/form_reschedule_fitness.xhtml"

    for attempt in range(2):
        try:
            r = session.get(HP, headers=BASE, timeout=25)

            vs = re.search(
                r'<input[^>]*name="javax\.faces\.ViewState"[^>]*value="([^"]+)"',
                r.text
            )
            if not vs:
                continue
            vs = vs.group(1)

            cid = "j_idt193"
            cm = re.search(
                r'<div[^>]*id="(j_idt\d+)"[^>]*class="[^"]*ui-chkbox',
                r.text
            )
            if cm:
                cid = cm.group(1)

            AH = {
                "Accept": "application/xml, text/xml, */*; q=0.01",
                "Content-Type": "application/x-www-form-urlencoded",
                "Faces-Request": "partial/ajax",
                "X-Requested-With": "XMLHttpRequest",
                "Origin": "https://vahan.parivahan.gov.in",
                "Referer": HP
            }

            # Office Select
            r = session.post(HB, headers=AH, data={
                "javax.faces.partial.ajax": "true",
                "javax.faces.source": "fit_c_office_to",
                "javax.faces.partial.execute": "fit_c_office_to",
                "javax.faces.behavior.event": "change",
                "homepageformid": "homepageformid",
                "fit_c_office_to_input": "1",
                "javax.faces.ViewState": vs
            }, timeout=20)

            m = re.search(
                r'<update id="j_id1:javax\.faces\.ViewState:0"><!\[CDATA\[(.*?)\]\]></update>',
                r.text
            )
            if m:
                vs = m.group(1)

            # Checkbox
            r = session.post(HB, headers=AH, data={
                "javax.faces.partial.ajax": "true",
                "javax.faces.source": cid,
                "javax.faces.partial.execute": cid,
                "javax.faces.partial.render": "proccedHomeButtonId",
                "javax.faces.behavior.event": "change",
                "homepageformid": "homepageformid",
                f"{cid}_input": "on",
                "javax.faces.ViewState": vs
            }, timeout=20)

            m = re.search(
                r'<update id="j_id1:javax\.faces\.ViewState:0"><!\[CDATA\[(.*?)\]\]></update>',
                r.text
            )
            if m:
                vs = m.group(1)

            # Proceed
            r = session.post(HB, headers=AH, data={
                "javax.faces.partial.ajax": "true",
                "javax.faces.source": "proccedHomeButtonId",
                "javax.faces.partial.execute": "@all",
                "proccedHomeButtonId": "proccedHomeButtonId",
                "homepageformid": "homepageformid",
                f"{cid}_input": "on",
                "javax.faces.ViewState": vs
            }, timeout=20)

            m = re.search(
                r'<update id="j_id1:javax\.faces\.ViewState:0"><!\[CDATA\[(.*?)\]\]></update>',
                r.text
            )
            if m:
                vs = m.group(1)

            # Dialog
            dlg = "j_idt536"
            dm = re.search(
                r'id="(j_idt\d+)"[^>]*class="[^"]*ui-button',
                r.text
            )
            if dm:
                dlg = dm.group(1)

            r = session.post(HB, headers=AH, data={
                "javax.faces.partial.ajax": "true",
                "javax.faces.source": dlg,
                "javax.faces.partial.execute": "@all",
                dlg: dlg,
                "homepageformid": "homepageformid",
                f"{cid}_input": "on",
                "javax.faces.ViewState": vs
            }, timeout=20)

            m = re.search(
                r'<update id="j_id1:javax\.faces\.ViewState:0"><!\[CDATA\[(.*?)\]\]></update>',
                r.text
            )
            if m:
                vs = m.group(1)

            # Login Page
            r = session.get(
                LI + "?faces-redirect=true",
                headers={**BASE, "Referer": HP},
                timeout=20
            )

            vs = re.search(
                r'<input[^>]*name="javax\.faces\.ViewState"[^>]*value="([^"]+)"',
                r.text
            )
            if not vs:
                continue
            vs = vs.group(1)

            fit = "j_idt506"
            fm = re.search(
                r'id="(j_idt\d+)"[^>]*type="submit"',
                r.text
            )
            if fm:
                fit = fm.group(1)

            session.post(
                LI,
                headers={
                    **BASE,
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Origin": "https://vahan.parivahan.gov.in",
                    "Referer": LI + "?faces-redirect=true"
                },
                data={
                    "loginForm": "loginForm",
                    fit: fit,
                    "javax.faces.ViewState": vs,
                    "fitbalcTest": "fitbalcTest",
                    "pur_cd": "86"
                },
                timeout=20
            )

            # Fitness Page
            r = session.get(
                FR,
                headers={**BASE, "Referer": LI + "?faces-redirect=true"},
                timeout=20
            )

            vs = re.search(
                r'<input[^>]*name="javax\.faces\.ViewState"[^>]*value="([^"]+)"',
                r.text
            )
            if not vs:
                continue
            vs = vs.group(1)

            # Validate - submit RC and chassis last 5
            r = session.post(FR, headers={**AH, "Referer": FR}, data={
                "javax.faces.partial.ajax": "true",
                "javax.faces.source": "balanceFeesFine:validate_dtls",
                "javax.faces.partial.execute": "@all",
                "javax.faces.partial.render": "balanceFeesFine:auth_panel",
                "balanceFeesFine:validate_dtls": "balanceFeesFine:validate_dtls",
                "balanceFeesFine": "balanceFeesFine",
                "balanceFeesFine:tf_reg_no": rc,
                "balanceFeesFine:tf_chasis_no": last5,
                "javax.faces.ViewState": vs
            }, timeout=20)

            # Extract mobile number
            for pattern in [
                r'id="balanceFeesFine:tf_mobile"[^>]*value="(\d{10})"',
                r'value="(\d{10})"[^>]*id="balanceFeesFine:tf_mobile"',
                r'tf_mobile[^>]*value="(\d{10})"'
            ]:
                m = re.search(pattern, r.text)
                if m and m.group(1)[0] in "6789":
                    return {
                        "success": True,
                        "reg_no": rc,
                        "mobile": m.group(1),
                        "chassis_last5": last5
                    }

            nums = re.findall(r'\b[6-9]\d{9}\b', r.text)
            if nums:
                return {
                    "success": True,
                    "reg_no": rc,
                    "mobile": nums[0],
                    "chassis_last5": last5
                }

        except Exception as e:
            print(f"Vahan API Error: {e}")
            pass

        if attempt == 0:
            time.sleep(2)

    return {
        "success": False,
        "reg_no": rc,
        "mobile": "Not Available",
        "chassis_last5": last5
    }

# ================= AUTO API ROUTE (FULLY AUTOMATED) =================
@app.route("/api/get-mobile", methods=["GET"])
def get_mobile_auto():
    """
    Auto-fetch chassis from Acko and then get mobile from Vahan
    Usage: /api/get-mobile?rc=MH01AB1234
    """
    # Get registration number from query parameter
    rc = request.args.get("rc", "").strip().upper()
    rc = re.sub(r'[^A-Z0-9]', '', rc)   # keep only letters and digits

    # Validation
    if not rc:
        return jsonify({
            "success": False,
            "error": "Missing parameter: rc (e.g., ?rc=MH01AB1234)"
        }), 400

    # Step 1: Get chassis number from Acko
    print(f"🔍 Fetching chassis for {rc} from Acko...")
    acko_result = get_chassis_from_acko(rc)
    
    if not acko_result["success"]:
        return jsonify({
            "success": False,
            "error": acko_result.get("error", "Could not fetch chassis from Acko"),
            "reg_no": rc
        }), 404
    
    chassis_last5 = acko_result["chassis_last5"]
    print(f"✅ Chassis last 5: {chassis_last5}")

    # Step 2: Get mobile number from Vahan
    print(f"📱 Fetching mobile for {rc} from Vahan...")
    result = get_mobile(rc, chassis_last5)
    
    # Add chassis info to response
    result["chassis_number"] = acko_result["chassis_number"]
    result["chassis_last5"] = chassis_last5
    
    return jsonify(result)

# ================= MANUAL API ROUTE (EXISTING) =================
@app.route("/api/mobile", methods=["GET"])
def mobile_info():
    """
    Manual entry route (requires chassis_last5)
    Usage: /api/mobile?rc=MH01AB1234&chassis_last5=12345
    """
    # Get registration number from query parameter
    rc = request.args.get("rc", "").strip().upper()
    rc = re.sub(r'[^A-Z0-9]', '', rc)   # keep only letters and digits

    # Get last 5 digits of chassis from query parameter
    last5 = request.args.get("chassis_last5", "").strip()

    # Validation
    if not rc:
        return jsonify({
            "success": False,
            "error": "Missing parameter: rc (e.g., ?rc=MH01AB1234)"
        }), 400

    if not last5:
        return jsonify({
            "success": False,
            "error": "Missing parameter: chassis_last5 (last 5 digits of chassis number)"
        }), 400

    if len(last5) != 5 or not last5.isdigit():
        return jsonify({
            "success": False,
            "error": "chassis_last5 must be exactly 5 digits"
        }), 400

    # Call the Vahan scraper
    result = get_mobile(rc, last5)
    return jsonify(result)

# ================= HEALTH CHECK =================
@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "ok",
        "message": "Vehicle mobile number finder API"
    })

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "service": "Vehicle Mobile Number Finder API",
        "endpoints": {
            "auto": "/api/get-mobile?rc=VEHICLE_NUMBER",
            "manual": "/api/mobile?rc=VEHICLE_NUMBER&chassis_last5=12345",
            "health": "/health"
        },
        "example": "/api/get-mobile?rc=MH01AB1234"
    })

# ================= START SERVER =================
if __name__ == "__main__":
    print("=" * 60)
    print("🚀 VEHICLE MOBILE NUMBER FINDER API")
    print("=" * 60)
    print("\n📌 AUTO ROUTE (Recommended):")
    print("   GET /api/get-mobile?rc=MH01AB1234")
    print("   → Auto-fetches chassis from Acko and then mobile from Vahan")
    print("\n📌 MANUAL ROUTE:")
    print("   GET /api/mobile?rc=MH01AB1234&chassis_last5=12345")
    print("   → Manual entry of chassis last 5 digits")
    print("\n📊 Health Check:")
    print("   GET /health")
    print("\n" + "=" * 60)
    print("🚀 Server running on http://127.0.0.1:5003")
    print("=" * 60)
    
    try:
        app.run(host="127.0.0.1", port=5003, debug=False)
    except Exception as e:
        print(f"\n❌ Failed to start server: {e}")
        print("💡 Try changing the port or running as Administrator")
        sys.exit(1)