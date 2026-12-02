from __future__ import annotations


def test_provisional_page_context_reaches_later_sections_within_budget():
    from src.generators.evidence_pack_generator import _findings_target_source_pages

    targets = [
        {
            "id": "early",
            "title": "Market growth",
            "pages": list(range(1, 15)),
            "key_point": "Market growth reached 25%.",
        },
        {
            "id": "later",
            "title": "Privacy protection",
            "pages": [30, 31],
            "key_point": "Privacy protection concerns reached 69%.",
        },
    ]
    spans = [
        {"id": f"pdf:p{page}", "page": page, "text": "Market growth reached 25%."}
        for page in range(1, 15)
    ] + [
        {"id": "pdf:p30", "page": 30, "text": "Section divider"},
        {
            "id": "pdf:p31",
            "page": 31,
            "text": "Privacy protection concerns reached 69%.",
        },
    ]

    excerpts = _findings_target_source_pages(targets, spans, provisional=True)

    assert len(excerpts) <= 24
    assert sum(len(str(item["text"])) for item in excerpts) <= 64000
    assert [item["page"] for item in excerpts[:12]] == list(range(1, 13))
    assert any(
        item["page"] == 31 and item["source_span_ids"] == ["pdf:p31"]
        for item in excerpts
    )


def test_provisional_page_context_keeps_unmatched_visual_source_page():
    from src.generators.evidence_pack_generator import _findings_target_source_pages

    targets = [
        {
            "id": "chart",
            "title": "Market outlook",
            "pages": [7],
            "key_point": "Advertising revenue rises 20%.",
        }
    ]
    spans = [{"id": "pdf:p7", "page": 7, "text": "Unlabeled visual chart."}]

    excerpts = _findings_target_source_pages(targets, spans, provisional=True)

    assert excerpts == [
        {"page": 7, "text": "Unlabeled visual chart.", "source_span_ids": ["pdf:p7"]}
    ]


def test_provisional_extension_preserves_original_character_budget():
    from src.generators.evidence_pack_generator import _findings_target_source_pages

    targets = [
        {"id": "early", "pages": list(range(1, 9))},
        {"id": "later", "pages": [30]},
    ]
    spans = [
        {"id": f"pdf:p{page}", "page": page, "text": "a" * 5000} for page in range(1, 9)
    ] + [{"id": "pdf:p30", "page": 30, "text": "Later source"}]

    excerpts = _findings_target_source_pages(targets, spans, provisional=True)

    assert [item["page"] for item in excerpts[:7]] == list(range(1, 8))
    assert len(str(excerpts[6]["text"])) == 2000
    assert any(item["page"] == 30 for item in excerpts)
    assert sum(len(str(item["text"])) for item in excerpts) <= 64000
