from live_poll_service import PollQuestion, poll_status


def test_poll_closes_at_the_attendance_target():
    question = PollQuestion("Choose a program", ("Food pantry", "Tutoring"))
    assert question.options == ("Food pantry", "Tutoring")
    assert poll_status({"Food pantry": 12, "Tutoring": 8}, 20) == "closed"
    assert poll_status({"Food pantry": 12}, 20) == "open"
