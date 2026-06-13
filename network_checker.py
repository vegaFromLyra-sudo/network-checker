#!/usr/bin/env python3
import re
import ipaddress
import json
import socket
import datetime
import platform
import subprocess
import urllib.request
import urllib.error


def get_local_ip():
    """
    Finds the system's local IP address.
    Filters loopback addresses (127.x.x.x)
    to ensure only the actual network IP is returned.
    """
    try:
        #Retrieves all IPv4 addresses associated with the system hostname.
        addr_info = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
        # Filtering loopback addresses (127.x.x.x)
        active_ips = [info[4][0] for info in addr_info if not info[4][0].startswith("127.")]
        return active_ips[0] if active_ips else "127.0.0.1"
    except Exception:
        # In case of any error, returns the loopback address.
        return "127.0.0.1"


def get_real_gateway():
    """
    Extracts the default gateway address from the operating system routing table.
    Different methods are used for Windows and Linux systems.
    """
    current_os = platform.system().lower()
    try:
        if current_os == "windows":
            # Using route pring in windows
            out = subprocess.check_output("route print 0.0.0.0", shell=True).decode("utf-8", errors="ignore")
            # finding default route via regex
            match = re.search(r"0\.0\.0\.0\s+0\.0\.0\.0\s+([\d\.]+)", out)
            if match:
                return match.group(1)
        elif current_os == "linux":
            # Using ip route in linux
            out = subprocess.check_output("ip route show default", shell=True).decode("utf-8")
            # The address following the keyword "via" is the Gateway
            parts = out.split()
            if "via" in parts:
                return parts[parts.index("via") + 1]
    except Exception:
        pass
    return "Unknown"


def check_subnet_type(ip_str):
    """
    Checks the type of subnet:
    - Private: internal network addresses (e.g. 192.168.x.x or 172.16.x.x)
    - Public: addresses that are reachable from the internet
    """
    try:
        return "Private" if ipaddress.ip_address(ip_str).is_private else "Public"
    except ValueError:
        return "Unknown"


def check_tcp_dns(timeout=3.5):
    """
    Checks a direct TCP connection to Google's DNS server (8.8.8.8) on port 53.
    Unlike DNS resolution, this function opens a real TCP connection
    to ensure that port 53 is reachable over the network.
    timeout: maximum time to wait for the connection (seconds)
    """
    try:
        # The with statement ensures that the socket is always properly closed, even if an error occurs
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            # Attempting a direct TCP connection to 8.8.8.8 on port 53
            result = sock.connect_ex(("8.8.8.8", 53))
        if result == 0:
            # A return code of 0 indicates that the connection was successful
            return {"status": "SUCCESS", "details": "TCP connection to 8.8.8.8:53 successful"}
        else:
            return {"status": "TIMEOUT", "details": f"TCP connection failed (error code: {result})"}
    except Exception as e:
        return {"status": "TIMEOUT", "details": f"TCP connection error: {str(e)}"}


def check_http_service(url, timeout=3.5):
    """
    Checks whether a URL is accessible via HTTP/HTTPS.
    The result has three possible states:

    * SUCCESS: The site is reachable
    * BLOCKED: The site is filtered or unreachable
    * FAILED: An unexpected error occurred

    """
    # Setting the User-Agent header to prevent blocking by certain servers.
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            # HTTP response
            return {"status": "SUCCESS", "details": f"HTTP {response.getcode()} OK"}
    except urllib.error.HTTPError as e:
        # HTTP 403 or 404 means website is accessible
        return {"status": "SUCCESS", "details": f"HTTP {e.code} (Accessible)"}
    except urllib.error.URLError:
        # URLError Due to filtering or unreachablity
        return {"status": "BLOCKED", "details": "Filtered / Unreachable"}
    except Exception as e:
        # Anyother Errors
        return {"status": "FAILED", "details": str(e)}


def main():
    """
    main function:
    1.Gets local network information
    2.Checks Internet Connectivity
    3.Checks Different Services
    4.Save report into a JSON file
    """
    now = datetime.datetime.now()
    print("\nStarting Network Diagnostics Tool...")
    print(f"Execution Time: {now.strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Getting local network infos
    local_ip = get_local_ip()
    gateway = get_real_gateway()
    subnet = check_subnet_type(local_ip)

    print("==================================================")
    print(f" [LOCAL] IP: {local_ip} | Subnet: {subnet} | Gateway: {gateway}")
    print("==================================================\n")

    # Checking If we are offline or not
    if local_ip == "127.0.0.1" or gateway == "Unknown":
        print("[CRITICAL] You are completely OFFLINE. No network connection.")
        with open("network_metrics.json", "w") as f:
            json.dump({"timestamp": now.isoformat(), "status": "OFFLINE"}, f)
        return

    # DNS check for internet connectivity
    print("Checking internet connectivity...")
    google_dns_test = check_tcp_dns()

    if google_dns_test["status"] != "SUCCESS":
        print("\n[ALERT] Local network is OK, but Internet is CUT OFF!")
        with open("network_metrics.json", "w") as f:
            json.dump({"timestamp": now.isoformat(), "status": "OFFLINE"}, f)
        return

    print("[ONLINE] Internet detected. Running diagnostics...\n")

    # Checking different services a making a report
    report_data = {
        "timestamp": now.isoformat(),
        "status": "ONLINE",
        "system_info": {
            "os": platform.system(),
            "local_ip": local_ip,
            "subnet_type": subnet,
            "default_gateway": gateway
        },
        "services": {
            "google_dns_tcp": google_dns_test,
            "youtube": check_http_service("https://youtube.com"),
            "hamrah_academy": check_http_service("https://hamrah.academy")
        }
    }

    # Printing results
    for service, res in report_data["services"].items():
        if res["status"] == "SUCCESS":
            icon = "[+]"
        elif res["status"] == "BLOCKED":
            icon = "[!]"
        else:
            icon = "[-]" 

        print(f" {icon} {service.upper():<16} : {res['status']:<10} -> {res['details']}")

    # Saving results into a JSON file
    with open("network_metrics.json", "w") as f:
        json.dump(report_data, f, indent=4)
    print(f"\n[SUCCESS] Metrics exported to 'network_metrics.json'")


if __name__ == "__main__":
    main()
