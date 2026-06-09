import socket
import datetime

def get_local_ip():
    """
    با این تابع ایپی محلی دستگاه رو پیدا میکنیم
    """
    try:
        # ایجاد  یک سوکت برای ارتباط با ایپی ورژن 4 و پرتکل یو دی پی
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        # اتصال به دی ان اس گوگل
        s.connect(("8.8.8.8",80))
        # گرفتن ایپی خودمان
        local_ip = s.getsockname()[0]
        s.close()
        hostname = socket.gethostname()
        active_ips = socket.gethostbyname_ex(hostname)[2]
        if local_ip not in active_ips:
            return active_ips[0] if active_ips else "127.0.0.1"
        
        return local_ip
    
    except Exception:
        # در صورت خطا ایپی لوکال هاست رو برمیگردونیم
        return "127.0.0.1"
    
def check_subnet_type(ip):
    """
    بررسی عمومی یا خصوصی بودن ساب نت
    """
    ip_parts = ip.split('.')
    part1 = int(ip_parts[0])
    part2 = int(ip_parts[1])
    if (part1 == 10) or \
       (part1 == 192 and part2 == 168) or \
       (part1 == 172 and 16 <= part2 <= 31) or \
       (part1 == 169 and part2 == 254):
        return "Private"
    else:
        return "Public"

def get_local_gateway(local_ip):
    """
    حدس ادرس گیت وی بر اساس ادرس لوکال
    """
    parts = local_ip.split('.')
    guessed_gateway = parts[0] + '.' + parts[1] + '.' + parts[2] + '.1'
    
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(1.0) # زمان انتظار ۱ ثانیه‌ای
        result = s.connect_ex((guessed_gateway, 53))
        s.close()
        
        if result == 0:
            return guessed_gateway
        else:
            return guessed_gateway + " (No Response - Likely Firewall/VPN)"
    except Exception:
        return guessed_gateway + " (Estimated)"

def check_connection(host, port):
    """
    این تابع اتصال را به یه یک ادرس و پورت مشخص را بررسی میکند و صحت آن را بررسی میکند
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2.0)
        result = s.connect_ex((host, port))
        s.close()
        return result == 0 # اگر صفر بود True برمی‌گرداند در غیر این صورت False
    except Exception:
        return False
    
def save_report_to_file(ip, subnet, gateway, google, blocked, mci, current_time):
    """ذخیره نتیجه روی یک فایل متنی"""
    try:
        google_str = "CONNECTED" if google else "DISCONNECTED"
        blocked_str = "CONNECTED" if blocked else "DISCONNECTED (Blocked/Timeout)"
        mci_str = "CONNECTED" if mci else "DISCONNECTED"
        
        # باز کردن فایل متنی برای اضافه کردن لاگ جدید
        with open("network_report.txt", "a", encoding="utf-8") as file:
            file.write(f"=== NETWORK REPORT - TIMESTAMP: {current_time} ===\n")
            file.write(f"Local IP:      {ip}\n")
            file.write(f"Subnet Type:   {subnet}\n")
            file.write(f"Local Gateway: {gateway}\n")
            file.write(f"Google DNS:    {google_str}\n")
            file.write(f"Blocked Site:  {blocked_str}\n")
            file.write(f"MCI Academy:   {mci_str}\n")
            file.write("-" * 60 + "\n\n")
        return True
    except Exception as e:
        print(f"Error saving log file: {e}")
        return False 

def main():
    """
    تابع اصلی اجرای برنامه
    """
    #چاپ تاریخ و ساعت 
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"Execution Time: {now}")
    print("=" * 50)
    print("Checking network status, please wait...\n")

    # گرفتن مشخصات اطلاعات لوکال
    my_ip = get_local_ip()
    if my_ip == "127.0.0.1":
        # اعلام شرایط افلاینی
        my_subnet = "N/A (Offline)"
        my_gateway = "N/A (Offline)"
        google_status = False
        blocked_status = False
        mci_status = False
    else:
        # ادامه در صورت انلاین بودن
        my_subnet = check_subnet_type(my_ip)
        my_gateway = get_local_gateway(my_ip)

        # تست اتصال به سرویس ها
        google_status = check_connection("8.8.8.8", 53)
        blocked_status = check_connection("youtube.com", 443)
        mci_status = check_connection("hamrah.academy", 443)

    # جاپ درون ترمینال
    print("[ LOCAL NETWORK INFO ]")
    print(f"Local IP Address: {my_ip}")
    print(f"Subnet Type:      {my_subnet}")
    print(f"Local Gateway:    {my_gateway}")

    print("\n[ INTERNET CONNECTIVITY STATUS ]")
    print("Google DNS (8.8.8.8):     ", "SUCCESS" if google_status else "FAILED ")
    print("Blocked Service (Youtube): ", "SUCCESS" if blocked_status else "FAILED (Blocked/Timeout)")
    print("Hammrah Academy:", "SUCCESS" if mci_status else "FAILED ")

    # ذخیره خروجی در یک فایل
    print("\n" + "=" * 50)
    if save_report_to_file(my_ip, my_subnet, my_gateway, google_status, blocked_status, mci_status, now):
        print("Report successfully saved to 'network_report.txt'.")
    else:
        print("Failed to save the report file.")


# شرط استاندارد پایتون برای اجرای تابع main
if __name__ == "__main__":
    main()
