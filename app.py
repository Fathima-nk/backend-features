from flask import Flask, jsonify
from student_improvement import student_improvement_tracker

app = Flask(__name__)


@app.route("/")
def home():
    return "Student Improvement API Running"


@app.route("/student-improvement/<int:student_id>", methods=["GET"])
def student_improvement(student_id):
    result = student_improvement_tracker(student_id)
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
