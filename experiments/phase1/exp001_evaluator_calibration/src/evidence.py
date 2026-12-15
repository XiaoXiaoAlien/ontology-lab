"""Evidence pointer inspection. This module has no gold or semantic labels."""


def inspect_pointer(documents, pointer):
    if pointer is None:
        return {"pointer_present": False, "evidence_exists": False, "location_accuracy": None}

    page = documents.get(pointer["document"], {}).get(str(pointer["page"]))
    start, end = pointer["start"], pointer["end"]
    valid_span = (
        page is not None and 0 <= start < end <= len(page)
        and page[start:end] == pointer["quote"]
    )
    return {
        "pointer_present": True,
        "evidence_exists": page is not None,
        "location_accuracy": valid_span,
    }
