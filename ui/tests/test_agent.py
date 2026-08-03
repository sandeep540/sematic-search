from ui.app.agent import Text2SQLResponse


def test_text2sql_response_validation():
    result = Text2SQLResponse.model_validate(
        {
            "question": "Show products",
            "sql": "SELECT style_number FROM products",
            "columns": ["style_number"],
            "rows": [{"style_number": "STYLE-001"}],
            "row_count": 1,
            "explanation": "One product was found.",
        }
    )

    assert result.row_count == 1
    assert result.rows[0]["style_number"] == "STYLE-001"
