from collections import OrderedDict
from flask import Flask, jsonify
from services.marks_trend import (
    calculate_exam_trend,
    calculate_attendance_trend,
    calculate_homework_trend
)

app = Flask(__name__)
app.json.sort_keys = False


def student_improvement_tracker(student_id):

    exam = calculate_exam_trend(student_id)
    attendance = calculate_attendance_trend(student_id)
    homework = calculate_homework_trend(student_id)

    # 🔹 nested function
    def calculate_overall_trend(trends):
        improving = trends.count("Improving")
        declining = trends.count("Declining")

        if declining >= 2:
            return "Declining"
        elif improving >= 2:
            return "Improving"
        else:
            return "Stable"

    # collect trends
    trend_list = [
        exam.get("trend"),
        attendance.get("trend"),
        homework.get("trend")
    ]

    overall_trend = calculate_overall_trend(trend_list)

    # suggestions
    suggestions = []

    if exam.get("trend") == "Declining":
        suggestions.append("Provide subject-specific academic support.")

    if attendance.get("trend") == "Declining":
        suggestions.append("Monitor attendance and communicate with guardians.")

    if homework.get("trend") == "Declining":
        suggestions.append("Ensure timely homework completion monitoring.")

    # overall suggestion
    if overall_trend == "Declining":
        suggestions.append("Overall performance is declining. Immediate intervention is required.")
    elif overall_trend == "Improving":
        suggestions.append("Student performance is improving. Encourage and maintain progress.")
    else:
        suggestions.append("Performance is stable. Continue current learning strategy.")

    # fallback
    if not suggestions:
        suggestions.append("Maintain current performance strategy.")

    return {
        "student_id": student_id,
        "exam_trend": exam,
        "attendance_trend": attendance,
        "homework_trend": homework,
        "overall_trend": overall_trend, 
        "intervention_suggestions": suggestions
    }


@app.route("/student-improvement/<int:student_id>", methods=["GET"])
def get_student_improvement(student_id):
    result = student_improvement_tracker(student_id)

    for key in ["exam_trend", "attendance_trend", "homework_trend"]:
        if key in result:
            old = result[key]
            result[key] = OrderedDict([
                ("trend", old.get("trend")),
                ("severity", old.get("severity")),
                ("reason", old.get("reason")),
            ])

    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)