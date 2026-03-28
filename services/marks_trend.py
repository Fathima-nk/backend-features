from flask import Flask, jsonify
from db import get_db_connection 
from collections import OrderedDict 

app = Flask(__name__)

def find_declining_subject(student_id, connection):
    cursor = connection.cursor(dictionary=True)
    
    query = """
        SELECT s.subject_name AS subject_name,
               im.date,
               m.marks_obtained,
               im.max_marks
        FROM marks m
        JOIN internal_marks im ON m.internal_id = im.id
        JOIN subjects s ON im.subject_id = s.id
        WHERE m.student_id = %s
        ORDER BY im.date ASC
    """
    
    cursor.execute(query, (student_id,))
    records = cursor.fetchall()
    
    if len(records) < 4:
        return None
    
    # Organize by subject
    subject_data = {}
    for r in records:
        subject = r["subject_name"]
        percent = (r["marks_obtained"] / r["max_marks"]) * 100
        
        if subject not in subject_data:
            subject_data[subject] = []
        subject_data[subject].append(percent)
    
    max_drop = 0
    worst_subject = None
    old_avg_val = 0
    recent_avg_val = 0
    
    for subject, scores in subject_data.items():
        if len(scores) < 2:
            continue
        
        mid = len(scores) // 2
        old_avg = sum(scores[:mid]) / len(scores[:mid])
        recent_avg = sum(scores[mid:]) / len(scores[mid:])
        
        drop = old_avg - recent_avg
        
        if drop > max_drop:
            max_drop = drop
            worst_subject = subject
            old_avg_val = old_avg
            recent_avg_val = recent_avg
    
    if worst_subject:
        return {
            "subject": worst_subject,
            "old_avg": round(old_avg_val, 1),
            "recent_avg": round(recent_avg_val, 1)
        }
    
    return None

def calculate_exam_trend(student_id):
    """Calculate overall exam performance trend with subject analysis."""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    query = """
        SELECT im.date,
               m.marks_obtained,
               im.max_marks
        FROM marks m
        JOIN internal_marks im ON m.internal_id = im.id
        WHERE m.student_id = %s
        ORDER BY im.date ASC
    """
    
    cursor.execute(query, (student_id,))
    records = cursor.fetchall()
    
    if len(records) < 4:
        connection.close()
        return OrderedDict([
            ("trend", "Not enough data"),
            ("severity", "Insufficient Data"),
            ("reason", "Need at least 4 exam records.")
        ])
    
    percentages = [(r["marks_obtained"] / r["max_marks"]) * 100 for r in records]
    mid = len(percentages) // 2
    old_avg = sum(percentages[:mid]) / len(percentages[:mid])
    recent_avg = sum(percentages[mid:]) / len(percentages[mid:])
    difference = recent_avg - old_avg
    
    # Determine trend
    if difference > 10:
        trend = "Improving"
        severity = "Strong Improvement"
        reason = f"Recent exams improved significantly (old: {old_avg:.1f}%, recent: {recent_avg:.1f}%)."
    elif difference > 3:
        trend = "Improving"
        severity = "Mild Improvement"
        reason = f"Exams slightly improved (old: {old_avg:.1f}%, recent: {recent_avg:.1f}%)."
    elif difference < -15:
        trend = "Declining"
        severity = "Severe Decline"
        reason = "Severe overall exam decline detected."
    elif difference < -5:
        trend = "Declining"
        severity = "Moderate Decline"
        reason = "Moderate overall exam decline."
    elif difference < -2:
        trend = "Declining"
        severity = "Mild Decline"
        reason = "Mild exam performance drop."
    else:
        trend = "Stable"
        severity = "Stable Performance"
        reason = f"Consistent exam performance (old: {old_avg:.1f}%, recent: {recent_avg:.1f}%)."
    
    # Add subject-specific decline reason if declining
    if trend == "Declining":
        decline_info = find_declining_subject(student_id, connection)
        if decline_info:
            reason = f"Declined mainly in {decline_info['subject']} ({decline_info['old_avg']}% → {decline_info['recent_avg']}%)."
    
    connection.close()
    return OrderedDict([
        ("reason", reason),
        ("trend", trend),
        ("severity", severity)
    ])

def calculate_attendance_trend(student_id):
    """Calculate attendance trend with detailed analysis."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = """
    SELECT am.status
    FROM attendance_marked am
    JOIN attendance a ON am.attendance_id = a.id
    WHERE am.student_id = %s
    ORDER BY a.date ASC
    """
    cursor.execute(query, (student_id,))
    records = cursor.fetchall()
    cursor.close()
    conn.close()
    
    if len(records) < 4:
        return OrderedDict([
            ("trend", "Not enough data"),
            ("severity", "Insufficient Data"),
            ("reason", "Need at least 4 attendance records.")
        ])
    
    scores = []
    late_count = 0
    absent_count = 0
    for r in records:
        status = r["status"].lower()
        if status == "present":
            scores.append(1.0)
        elif status == "late":
            scores.append(0.5)
            late_count += 1
        else:  # absent
            scores.append(0.0)
            absent_count += 1
    
    mid = len(scores) // 2
    old_avg = sum(scores[:mid]) / mid
    recent_avg = sum(scores[mid:]) / (len(scores) - mid)
    difference = recent_avg - old_avg
    
    if difference > 0.05:
        trend = "Improving"
        severity = "Strong Improvement"
        reason = f"Attendance improved (old: {old_avg:.1%}, recent: {recent_avg:.1%}). {late_count} lates, {absent_count} absences."
    elif difference < -0.05:
        trend = "Declining"
        severity = "Moderate Decline"
        reason = f"Attendance dropped (old: {old_avg:.1%}, recent: {recent_avg:.1%}). {late_count} lates, {absent_count} absences."
    else:
        trend = "Stable"
        severity = "Stable Performance"
        reason = f"Consistent attendance (old: {old_avg:.1%}, recent: {recent_avg:.1%}). {late_count} lates, {absent_count} absences."
    
    return OrderedDict([
        ("trend", trend),
        ("severity", severity),
        ("reason", reason)
    ])

def calculate_homework_trend(student_id):
    """Calculate homework trend with points/remarks analysis."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = """
    SELECT ha.points, ha.remarks
    FROM homework_assignments ha
    WHERE ha.student_id = %s
    ORDER BY ha.id ASC
    """
    cursor.execute(query, (student_id,))
    records = cursor.fetchall()
    cursor.close()
    conn.close()
    
    if len(records) < 3:
        return OrderedDict([
            ("trend", "Not enough data"),
            ("severity", "Insufficient Data"),
            ("reason", "Need at least 3 homework records.")
        ])
    
    scores = []
    late_count = 0
    max_points = 1
    for r in records:
        points = r["points"] or 0
        remarks = (r["remarks"] or "").lower()
        max_points = max(max_points, points or 10)
        
        if points > 0:
            scores.append(min(1.0, points / max_points))
        elif "late" in remarks:
            scores.append(0.5)
            late_count += 1
        else:
            scores.append(0.0)
    
    mid = len(scores) // 2
    old_avg = sum(scores[:mid]) / mid
    recent_avg = sum(scores[mid:]) / (len(scores) - mid)
    difference = recent_avg - old_avg
    
    if difference > 0.1:
        trend = "Improving"
        severity = "Strong Improvement"
        reason = f"Homework improved (old: {old_avg:.1%}, recent: {recent_avg:.1%}). {late_count} late submissions."
    elif difference < -0.1:
        trend = "Declining"
        severity = "Moderate Decline"
        reason = f"Homework declined (old: {old_avg:.1%}, recent: {recent_avg:.1%}). {late_count} late submissions."
    else:
        trend = "Stable"
        severity = "Stable Performance"
        reason = f"Consistent homework (old: {old_avg:.1%}, recent: {recent_avg:.1%}). {late_count} late submissions."
    
    return OrderedDict([
        ("trend", trend),
        ("severity", severity),
        ("reason", reason)
    ])

def student_improvement_tracker(student_id):
    """Main tracker with risk-based suggestions."""
    exam = calculate_exam_trend(student_id)
    attendance = calculate_attendance_trend(student_id)
    homework = calculate_homework_trend(student_id)
    
    # Generate suggestions based on declining trends
    suggestions = []
    if exam["trend"] == "Declining":
        suggestions.append("Provide subject-specific academic support.")
    if attendance["trend"] == "Declining":
        suggestions.append("Monitor attendance and communicate with guardians.")
    if homework["trend"] == "Declining":
        suggestions.append("Ensure timely homework completion monitoring.")
    
    if not suggestions:
        suggestions.append("Maintain current performance strategy.")
    
    return {
        "student_id": student_id,
        "exam_trend": exam,
        "attendance_trend": attendance,
        "homework_trend": homework,
        "intervention_suggestions": suggestions
    }

@app.route("/student-improvement/<int:student_id>", methods=["GET"])
def get_student_improvement(student_id):
    result = student_improvement_tracker(student_id)
    return jsonify(result, sort_keys=False)

if __name__ == "__main__":
    app.run(debug=True)
