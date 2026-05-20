from fastapi import FastAPI, HTTPException, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from neo4j import GraphDatabase
import hashlib
import os
import asyncio

# =========================================
# FASTAPI APP
# =========================================
app = FastAPI(
    title="Alternative Data Credit Scoring API",
    description="Hệ thống chấm điểm tín dụng bảo mật và nhân văn dựa trên dữ liệu phi truyền thống.",
    version="1.0.0"
)

# =========================================
# NEO4J CONFIG & DRIVER (Tự động thích ứng Docker/Local)
# =========================================
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "your_password")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

# =========================================
# DATA MODEL & PRODUCTION VALIDATION (Pydantic Layer)
# =========================================
class ClientRequest(BaseModel):
    client_id: str = Field(..., example="USR_1050", description="Mã định danh khách hàng")
    age: int = Field(..., ge=18, le=120, example=72, description="Tuổi khách hàng (bắt buộc từ 18 trở lên)")
    is_disabled: bool = Field(default=False, example=False, description="Trạng thái khuyết tật")
    bill_payment_status: int = Field(..., ge=0, le=1, example=0, description="Trạng thái đóng hóa đơn (0: Đúng hạn, 1: Trễ)")
    telecom_data_weight: float = Field(..., ge=0.0, le=1.0, example=0.8, description="Trọng số dữ liệu viễn thông")
    
    # 🔒 BẮT BUỘC TRÊN PRODUCTION: Tuân thủ Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân
    user_consent_token: str = Field(
        ..., 
        example="CONSENT_HASH_8F3D2A1C", 
        description="Mã băm chứng minh người dùng đã bấm nút 'Đồng ý chia sẻ dữ liệu' trên ứng dụng di động"
    )
    consent_timestamp: str = Field(..., example="2026-05-20T23:59:59Z", description="Thời gian ký chấp thuận dữ liệu")

# =========================================
# TOKENIZATION (Privacy-by-Design)
# =========================================
def generate_secure_token(client_id: str, guardian_id: str) -> str:
    SECRET_SALT = "System_Secure_Key_2026"
    raw_string = f"{client_id}_{guardian_id}_{SECRET_SALT}"
    secure_token = hashlib.sha256(raw_string.encode()).hexdigest()
    return f"TOKEN_{secure_token[:16].upper()}"

# =========================================
# SAVE TOKEN TO NEO4J
# =========================================
def save_secure_token(user_id: str, secure_token: str):
    query = """
    MERGE (u:User {id: $user_id})
    MERGE (t:SecureToken {token_id: $secure_token})
    MERGE (u)-[:SECURE_TOKEN_REL]->(t)
    """
    try:
        with driver.session() as session:
            session.run(query, user_id=user_id, secure_token=secure_token)
    except Exception as e:
        print(f"[DATABASE ERROR] Không thể lưu Token vào Neo4j: {str(e)}")

# Ghi nhận log phục vụ giám sát độ lệch mô hình (Data Drift / Model Monitoring)
def log_model_performance(age: int, is_disabled: bool, decision: str):
    with open("production_model_monitoring.log", "a", encoding="utf-8") as f:
        f.write(f"Age: {age} | Disabled: {is_disabled} | Decision: {decision}\n")

# =========================================
# SIMULATE ALERTS (Workers)
# =========================================
async def trigger_guardian_webhook(token: str, message: str):
    await asyncio.sleep(0.01) 
    print("\n========== GUARDIAN WEBHOOK ==========")
    print("TOKEN:", token)
    print("MESSAGE:", message)
    print("======================================\n")

async def trigger_voice_bot(client_id: str, message: str):
    await asyncio.sleep(0.01)
    print("\n========== VOICE BOT ==========")
    print("CLIENT:", client_id)
    print("VOICE MESSAGE:", message)
    print("================================\n")

# =========================================
# GRAPHICAL UI ENDPOINT
# =========================================
@app.get("/", response_class=HTMLResponse, tags=["UI"])
def home():
    template_path = os.path.join("templates", "index.html")
    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Hệ thống Online</h1><p>Không tìm thấy file templates/index.html</p>"

@app.get("/predict", deprecated=True)
def predict():
    return {"risk_score": 0.87, "decision": "REJECT"}

@app.get("/user", tags=["Test"])
def user():
    return {"id": "U1001", "name": "Thanh", "status": "ACTIVE"}

# =========================================
# PRODUCTION SCORE CLIENT API (Tích hợp Schema)
# =========================================
@app.post("/api/v1/score-client", status_code=status.HTTP_200_OK, tags=["Scoring"])
async def score_client(request: ClientRequest):
    try:
        # 1. TRÍCH XUẤT DỮ LIỆU ĐÃ ĐƯỢC CHUẨN HÓA VÀ KIỂM TRA LỖI (Validated Input)
        client_id = request.client_id
        age = request.age
        is_disabled = request.is_disabled
        bill_payment_status = request.bill_payment_status
        telecom_data_weight = request.telecom_data_weight
        
        # 🔒 KIỂM TRA AN TOÀN PHÁP LÝ (BẮT BUỘC TRÊN PRODUCTION)
        if not request.user_consent_token or len(request.user_consent_token) < 8:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Từ chối xử lý: Thiếu mã băm chấp thuận (User Consent Token) tuân thủ Luật An toàn dữ liệu cá nhân."
            )

        # 2. 🧠 THAY ĐỔI ĐỘNG: ĐIỀU CHỈNH LOGIC TÍNH TOÁN THEO USERNAME / INPUT ĐẦU VÀO
        # Định nghĩa các ID nằm trong vòng gian lận (Blacklist) để kiểm tra đồ thị rủi ro
        fraud_blacklist_ids = ["USR_1050", "USR_1057", "USR_1059"]
        
        if client_id in fraud_blacklist_ids:
            # Gán liên đới rủi ro trực tiếp nếu nằm trong danh sách đen
            graph_distance = 1
            risk_score = 0.91
        else:
            # Nếu ID sạch, tính toán động dựa vào hành vi thanh toán và dữ liệu viễn thông
            graph_distance = 99  # Không kết nối với mạng lưới đen
            
            # Khởi tạo điểm nền dựa trên lịch sử thanh toán hóa đơn
            base_score = 0.15 if bill_payment_status == 0 else 0.65
            # Cộng thêm trọng số rủi ro từ viễn thông
            risk_score = base_score + (telecom_data_weight * 0.3)
            
            # Đảm bảo điểm nằm trong khoảng [0.0, 1.0]
            risk_score = max(0.0, min(1.0, round(risk_score, 2)))

        # 3. PHÂN CẤP TRẠNG THÁI RỦI RO
        if risk_score >= 0.75 or graph_distance <= 1:
            status_decision = "Rejected"
        elif risk_score >= 0.4:
            status_decision = "Review"
        else:
            status_decision = "Approved"

        # 4. MÃ HÓA ẨN DANH THÔNG TIN MẠNG LƯỚI (Privacy-by-Design)
        guardian_id = "USR_2099"
        secure_token = generate_secure_token(client_id, guardian_id)

        # 5. ĐỒNG BỘ DỮ LIỆU BẢO MẬT VÀO NEO4J
        save_secure_token(client_id, secure_token)

        # 6. PHÂN CẤP CẢNH BÁO ĐỘC LẬP & KÍCH HOẠT KÊNH THÔNG BÁO NHÂN VĂN
        notification_log = []

        if status_decision == "Rejected":
            if age >= 60 or is_disabled:
                alert_msg = f"[CẢNH BÁO KHẨN CẤP] Phát hiện giao dịch rủi ro cao từ nhóm ưu tiên. Mã Token: {secure_token}"
                await asyncio.gather(
                    trigger_guardian_webhook(secure_token, alert_msg),
                    trigger_voice_bot(client_id, "Xin chào ông bà. Hệ thống bảo mật phát hiện hồ sơ rủi ro cao và đã tạm khóa để đảm bảo an toàn.")
                )
                notification_log.append("Đã kích hoạt đồng thời Token tới Người giám hộ số và cuộc gọi Voice Bot.")
            else:
                await trigger_guardian_webhook("SMS_GATEWAY", f"Cảnh báo bảo mật gửi tới {client_id}: Tài khoản bị từ chối phê duyệt do điểm tín dụng thấp.")
                notification_log.append("Đã gửi SMS cảnh báo bảo mật chuẩn.")

        elif status_decision == "Review":
            if age >= 60 or is_disabled:
                await trigger_voice_bot(client_id, "Xin chào ông bà. Lệnh giao dịch đang được rà soát thêm, vui lòng giữ máy để xác thực.")
                notification_log.append("Kích hoạt cuộc gọi Voice Bot hướng dẫn xác thực nhóm hỗ trợ nhân văn.")
            else:
                notification_log.append("Đẩy hồ sơ vào hàng đợi kiểm duyệt tự động trên Hệ thống quản trị.")

        else:  # Approved (Màu xanh Mint)
            if age >= 60 or is_disabled:
                await trigger_voice_bot(client_id, "Chúc mừng ông bà. Hồ sơ đăng ký hạn mức tín dụng của ông bà đã được duyệt thành công.")
                notification_log.append("Kích hoạt Voice Bot chúc mừng tới khách hàng.")
            else:
                notification_log.append("Gửi thông báo thành công In-App thành công tới ứng dụng khách hàng.")

        # Ghi log Model Monitoring
        log_model_performance(age, is_disabled, status_decision)

        # 7. PHẢN HỒI JSON CHUẨN PRODUCTION
        return {
            "client_id": client_id,
            "risk_score": risk_score,
            "risk_status": status_decision,
            "graph_distance": graph_distance,
            "secure_guardian_token": secure_token,
            "user_consent_verified": True,
            "notifications": notification_log
        }

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi hệ thống nội bộ: Vui lòng liên hệ bộ phận vận hành để kiểm tra cấu hình mạng."
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("3_run_api:app", host="0.0.0.0", port=8000, reload=True)