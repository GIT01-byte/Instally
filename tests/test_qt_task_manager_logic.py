from frontend.task_result import _classify_result


def test_classify_result_precedence():
    assert _classify_result(True, True, True, True, False) == ("cancelled", "⏹", "Отменено")
    assert _classify_result(False, True, True, True, False)[0] == "timeout"
    assert _classify_result(False, False, True, True, False)[0] == "failed"
    assert _classify_result(False, False, False, True, False)[0] == "already_installed"
    assert _classify_result(False, False, False, True, True)[0] == "success"
    assert _classify_result(False, False, False, False, False)[0] == "success"
