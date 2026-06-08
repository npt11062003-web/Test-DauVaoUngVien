import streamlit as st
import json
import random
import pandas as pd
from datetime import datetime
from pathlib import Path


# ==============================
# 1. CẤU HÌNH APP
# ==============================

st.set_page_config(
    page_title="RDF Entry Test",
    layout="wide"
)

QUESTION_FILE = Path("questions.json")
RESULT_FILE = Path("results.csv")


# ==============================
# 2. BẢNG QUY ĐỔI ĐÁP ÁN
# ==============================

LEVEL_MAP = {
    "A": {
        "level": "L0",
        "name": "Simulated Recognition",
        "score": 0
    },
    "B": {
        "level": "L1",
        "name": "Reactive Recognition",
        "score": 1
    },
    "C": {
        "level": "L2",
        "name": "Selective Recognition",
        "score": 2
    },
    "D": {
        "level": "L3",
        "name": "Analytical Recognition",
        "score": 3
    },
    "E": {
        "level": "L4",
        "name": "Reconstructive Recognition",
        "score": 4
    }
}

LEVEL_EXPLAIN = {
    "L0": "Simulated Recognition – trả lời theo hình ảnh, theo điều xã hội mong đợi.",
    "L1": "Reactive Recognition – phản ứng nhanh, cảm xúc, xử lý tức thời.",
    "L2": "Selective Recognition – tin vào kinh nghiệm, chọn lọc dữ liệu, có thiên kiến.",
    "L3": "Analytical Recognition – phân tích, kiểm chứng, tìm dữ liệu.",
    "L4": "Reconstructive Recognition – tư duy hệ thống, chiến lược, nhìn hệ quả chuỗi."
}


# ==============================
# 3. HÀM ĐỌC CÂU HỎI
# ==============================

def load_questions():
    if not QUESTION_FILE.exists():
        st.error("Không tìm thấy file questions.json")
        st.stop()

    with open(QUESTION_FILE, "r", encoding="utf-8") as file:
        questions = json.load(file)

    return questions


# ==============================
# 4. HÀM TẠO BÀI TEST MỚI
# ==============================

def start_new_test(number_of_questions):
    questions = load_questions()

    selected_questions = random.sample(
        questions,
        min(number_of_questions, len(questions))
    )

    randomized_questions = []

    for question in selected_questions:
        options = []

        for original_key, option_text in question["options"].items():
            level_info = LEVEL_MAP[original_key]

            options.append({
                "text": option_text,
                "original_key": original_key,
                "level": level_info["level"],
                "level_name": level_info["name"],
                "score": level_info["score"]
            })

        random.shuffle(options)

        randomized_questions.append({
            "id": question["id"],
            "case": question["case"],
            "question": question["question"],
            "options": options
        })

        # Tạo mã lượt test mới
        new_test_code = datetime.now().strftime("RDF-%Y%m%d-%H%M%S")


        # Xoá câu trả lời cũ và thông tin người làm test cũ
        keys_to_clear = [
            "candidate_name",
            "candidate_phone",
            "candidate_email",
            "candidate_role"
        ]

        # Tạo mã lượt test mới, có microsecond để không bị trùng
        new_test_code = datetime.now().strftime("RDF-%Y%m%d-%H%M%S-%f")

        # Xoá các key cũ nếu có
        for key in list(st.session_state.keys()):
            if (
                    key.startswith("question_")
                    or key.startswith("candidate_name_")
                    or key.startswith("candidate_phone_")
                    or key.startswith("candidate_email_")
                    or key.startswith("candidate_role_")
            ):
                del st.session_state[key]

        st.session_state.questions = randomized_questions
        st.session_state.started = True
        st.session_state.submitted = False
        st.session_state.test_code = new_test_code
# ==============================
# 5. HÀM CHẤM ĐIỂM
# ==============================

def calculate_result(answers):
    counts = {
        "L0": 0,
        "L1": 0,
        "L2": 0,
        "L3": 0,
        "L4": 0
    }

    details = []

    for question in st.session_state.questions:
        qid = str(question["id"])
        selected_index = answers.get(qid)

        selected_option = question["options"][selected_index]
        level = selected_option["level"]

        counts[level] += 1

        details.append({
            "case": question["case"],
            "question": question["question"],
            "selected_answer": selected_option["text"],
            "original_key": selected_option["original_key"],
            "level": level,
            "level_name": selected_option["level_name"],
            "score": selected_option["score"]
        })

    total = sum(counts.values())

    percentages = {}

    for level, count in counts.items():
        if total > 0:
            percentages[level] = round(count / total * 100, 2)
        else:
            percentages[level] = 0

    ranking = sorted(
        counts.keys(),
        key=lambda level: percentages[level],
        reverse=True
    )

    primary = ranking[0]
    secondary = ranking[1]

    average_score = round(
        sum(item["score"] for item in details) / total,
        2
    )

    return counts, percentages, primary, secondary, average_score, details


# ==============================
# 6. HÀM LƯU KẾT QUẢ
# ==============================

def save_result(candidate, counts, percentages, primary, secondary, average_score):
    row = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "test_code": st.session_state.test_code,
        "name": candidate["name"],
        "phone": candidate["phone"],
        "email": candidate["email"],
        "role": candidate["role"],
        "primary": primary,
        "secondary": secondary,
        "recognition_trend": f"{primary} → {secondary}",
        "average_score": average_score,
        "L0_count": counts["L0"],
        "L1_count": counts["L1"],
        "L2_count": counts["L2"],
        "L3_count": counts["L3"],
        "L4_count": counts["L4"],
        "L0_percent": percentages["L0"],
        "L1_percent": percentages["L1"],
        "L2_percent": percentages["L2"],
        "L3_percent": percentages["L3"],
        "L4_percent": percentages["L4"]
    }

    new_data = pd.DataFrame([row])

    if RESULT_FILE.exists():
        old_data = pd.read_csv(RESULT_FILE)
        final_data = pd.concat([old_data, new_data], ignore_index=True)
    else:
        final_data = new_data

    final_data.to_csv(RESULT_FILE, index=False, encoding="utf-8-sig")


# ==============================
# 7. GIAO DIỆN APP
# ==============================

st.title("RDF Entry Test – Đánh giá xu thế nhận thức đầu vào")

st.write(
    "Bài test này dùng để đánh giá xu hướng nhận thức của ứng viên "
    "thay vì chỉ dựa vào bằng cấp, kinh nghiệm hoặc câu trả lời phỏng vấn."
)

with st.sidebar:
    st.header("Thiết lập bài test")

    number_of_questions = st.selectbox(
        "Số câu hỏi mỗi lượt test",
        [5, 10, 20, 30, 40, 50],
        index=3
    )

    if st.button("Tạo bài test mới"):
        start_new_test(number_of_questions)
        st.rerun()


if "started" not in st.session_state:
    st.warning("Bấm 'Tạo bài test mới' để bắt đầu.")
    st.stop()


st.info(f"Mã lượt test: {st.session_state.test_code}")


with st.form("test_form"):
    st.subheader("Thông tin người làm test")

    col1, col2 = st.columns(2)

    with col1:
        name = st.text_input(
            "Họ tên *",
            key=f"candidate_name_{st.session_state.test_code}"
        )

        phone = st.text_input(
            "Số điện thoại",
            key=f"candidate_phone_{st.session_state.test_code}"
        )

    with col2:
        email = st.text_input(
            "Email",
            key=f"candidate_email_{st.session_state.test_code}"
        )

        role = st.text_input(
            "Vị trí ứng tuyển / vị trí cần đánh giá",
            key=f"candidate_role_{st.session_state.test_code}"
        )
    st.divider()

    st.subheader("Câu hỏi tình huống")

    answers = {}

    for index, question in enumerate(st.session_state.questions, start=1):
        st.markdown(f"### Câu {index}")
        st.write(question["question"])

        option_texts = [
            option["text"]
            for option in question["options"]
        ]

        selected = st.radio(
            "Chọn phương án gần nhất với cách bạn thường xử lý:",
            options=list(range(len(option_texts))),
            format_func=lambda i, option_texts=option_texts: option_texts[i],
            key=f"question_{st.session_state.test_code}_{question['id']}",
            index=None
        )

        answers[str(question["id"])] = selected

    submitted = st.form_submit_button("Nộp bài và chấm kết quả")


if submitted:
    if not name.strip():
        st.error("Vui lòng nhập họ tên.")
        st.stop()

    unanswered = [
        qid for qid, answer in answers.items()
        if answer is None
    ]

    if unanswered:
        st.error(f"Còn {len(unanswered)} câu chưa trả lời.")
        st.stop()

    candidate = {
        "name": name.strip(),
        "phone": phone.strip(),
        "email": email.strip(),
        "role": role.strip()
    }

    counts, percentages, primary, secondary, average_score, details = calculate_result(answers)

    save_result(
        candidate,
        counts,
        percentages,
        primary,
        secondary,
        average_score
    )

    st.success("Đã chấm xong kết quả.")

    st.subheader("Kết quả Recognition Distribution")

    result_table = pd.DataFrame([
        {
            "Cấp độ": level,
            "Diễn giải": LEVEL_EXPLAIN[level],
            "Số lần chọn": counts[level],
            "Tỷ lệ %": percentages[level]
        }
        for level in ["L0", "L1", "L2", "L3", "L4"]
    ])

    st.dataframe(result_table, use_container_width=True)

    st.bar_chart(
        result_table.set_index("Cấp độ")["Tỷ lệ %"]
    )

    st.subheader("Kết luận")

    st.write(f"**Xu hướng chính:** {primary}")
    st.write(LEVEL_EXPLAIN[primary])

    st.write(f"**Xu hướng phụ:** {secondary}")
    st.write(LEVEL_EXPLAIN[secondary])

    st.write(f"**Recognition Trend:** {primary} → {secondary}")

    st.write(f"**Điểm trung bình:** {average_score}")

    if primary == "L0":
        st.warning(
            "Ứng viên có xu hướng trả lời theo hình ảnh hoặc điều xã hội mong đợi. "
            "Nên phỏng vấn sâu hơn, không nên kết luận ngay."
        )

    elif primary == "L1":
        st.info(
            "Ứng viên có xu hướng phản ứng nhanh. "
            "Phù hợp việc cần thực thi nhanh nhưng cần kiểm soát bằng quy trình."
        )

    elif primary == "L2":
        st.info(
            "Ứng viên có kinh nghiệm thực tế nhưng có thể bị thiên kiến. "
            "Nên kiểm tra thêm khả năng dùng dữ liệu."
        )

    elif primary == "L3":
        st.success(
            "Ứng viên có xu hướng phân tích và kiểm chứng dữ liệu. "
            "Phù hợp vị trí phân tích, vận hành, QA/QC, tư vấn giải pháp."
        )

    elif primary == "L4":
        st.success(
            "Ứng viên có xu hướng tư duy hệ thống và chiến lược. "
            "Phù hợp vị trí quản lý, thiết kế quy trình, cải tiến hệ thống."
        )

    with st.expander("Xem chi tiết từng câu trả lời"):
        detail_table = pd.DataFrame(details)
        st.dataframe(detail_table, use_container_width=True)