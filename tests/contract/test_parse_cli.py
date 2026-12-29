"""Output and exit status of the parse subcommand."""

import pytest

from qnlp_ptbr.cli import main


def test_parse_shows_construction_and_types(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["parse", "Ana ajuda Bia"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "Construção: svo",
        "Ana: n",
        "ajuda: n.r @ s @ n.l",
        "Bia: n",
    ]


@pytest.mark.parametrize(
    ("sentence", "code"),
    [
        ("Ana programa sensor", "lexico"),
        ("Ana ajuda", "fora-da-gramatica"),
        ("médicas trata paciente", "concordancia"),
        ("Ana limpa cura", "ambigua"),
    ],
)
def test_parse_reports_rejection(
    sentence: str, code: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["parse", sentence]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"{code}: ")
    assert captured.err.removeprefix(f"{code}: ").strip()
