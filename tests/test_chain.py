from chain import match


def test_topic_and_file():
    assert match("Is there SQL injection in vulnerable.py?") == "sql injection"


def test_question_without_file_goes_to_normal_routing():
    assert match("What is SQL injection?") is None


def test_file_without_topic_goes_to_normal_routing():
    assert match("review vulnerable.py") is None