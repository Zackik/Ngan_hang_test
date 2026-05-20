import requests
import random
import time
from datetime import datetime

# Cấu hình URL của API đang chạy local
API_URL = "http://127.0.0.1:8000/api/v1/score-client"

def generate_mock_client(index: int) -> dict:
    """Tự động sinh ngẫu nhiên 1,000 thực thể khách hàng phản ánh hành vi thực tế"""
    # Tạo ngẫu nhiên tuổi từ 18 đến 85
    age = random.randint(18, 85)
    
    # Tỷ lệ ngẫu nhiên người khuyết tật khoảng 5%
    is_disabled = random.choices([True, False], weights=[5, 95])[0]
    
    # Trạng thái đóng hóa đơn (0: Đúng hạn, 1: Trễ)
    bill_payment_status = random.choices([0, 1], weights=[80, 20])[0]
    
    # Trọng số dữ liệu viễn thông ngẫu nhiên từ 0.1 đến 1.0
    telecom_data_weight = round(random.uniform(0.1, 1.0), 2)
    
    # Giả lập mã băm bảo mật tuân thủ Nghị định 13
    user_consent_token = f"CONSENT_HASH_{random.randint(1000, 9999)}A{index}"
    current_timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    
    return {
        "client_id": f"USR_{1000 + index}",
        "age": age,
        "is_disabled": is_disabled,
        "bill_payment_status": bill_payment_status,
        "telecom_data_weight": telecom_data_weight,
        "user_consent_token": user_consent_token,
        "consent_timestamp": current_timestamp
    }

def run_batch_test(total_requests: int = 100):
    print(f"🚀 Bắt đầu tiến hành bắn {total_requests} request kiểm thử tự động...")
    start_time = time.time()
    
    success_count = 0
    error_count = 0
    
    for i in range(1, total_requests + 1):
        payload = generate_mock_client(i)
        try:
            response = requests.post(API_URL, json=payload, timeout=5)
            if response.status_code == 200:
                res_data = response.json()
                
                # 🛠️ SỬA TẠI ĐÂY: Dùng .get() để lấy "risk_status", nếu không có thì lấy "decision", nếu không có nữa thì để "N/A"
                status_decision = res_data.get("risk_status", res_data.get("decision", "N/A"))
                
                success_count += 1
                print(f"[Request {i}/{total_requests}] OK - Client: {payload['client_id']} | Age: {payload['age']} | Status: {status_decision}")
            else:
                error_count += 1
                print(f"[Request {i}/{total_requests}] FAILED với mã lỗi: {response.status_code}")
        except Exception as e:
            error_count += 1
            print(f"[Request {i}/{total_requests}] EXCEPTION: {str(e)}")
            
        # Thêm một khoảng trễ nhỏ 0.05 giây để không làm nghẽn terminal log
        time.sleep(0.05)
        
    end_time = time.time()
    print("\n" + "="*40)
    print("📊 KẾT QUẢ KIỂM THỬ TỰ ĐỘNG (SUMMARY)")
    print(f"- Tổng số request gửi đi: {total_requests}")
    print(f"- Thành công (200 OK): {success_count}")
    print(f"- Thất bại: {error_count}")
    print(f"- Tổng thời gian thực thi: {round(end_time - start_time, 2)} giây")
    print("="*40)

if __name__ == "__main__":
    # Đảm bảo uvicorn của bạn đang chạy ở cổng 8000 trước khi chạy script này
    # Bạn có thể nâng số lượng lên 1,000 để mô phỏng toàn vẹn Giai đoạn 1 của PoC
    run_batch_test(total_requests=50)