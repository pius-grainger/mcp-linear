"""GraphQL node -> flat dict. Pure functions, no I/O.

Linear UUIDs are deliberately dropped: every tool addresses issues by their
human identifier, so a UUID in the output is noise the model cannot use.
"""


def nodes(connection: dict | None) -> list[dict]:
    """Unwrap a GraphQL `{"nodes": [...]}` connection, tolerating None."""
    if not connection:
        return []
    return connection.get("nodes") or []


def issue(node: dict) -> dict:
    return {
        "identifier": node.get("identifier"),
        "title": node.get("title"),
        "description": node.get("description") or "",
        "state": (node.get("state") or {}).get("name"),
        "assignee": (node.get("assignee") or {}).get("displayName"),
        "team": (node.get("team") or {}).get("key"),
        "priority": node.get("priority"),
        "labels": [label.get("name") for label in nodes(node.get("labels"))],
        "url": node.get("url"),
        "branch_name": node.get("branchName"),
        "created_at": node.get("createdAt"),
        "updated_at": node.get("updatedAt"),
    }


def comment(node: dict) -> dict:
    return {
        "author": (node.get("user") or {}).get("displayName"),
        "body": node.get("body"),
        "created_at": node.get("createdAt"),
    }


def _issue_ref(node: dict | None) -> dict | None:
    """The minimum needed to name another issue: who it is and where it stands."""
    if not node or not node.get("identifier"):
        return None
    return {
        "identifier": node.get("identifier"),
        "title": node.get("title"),
        "state": (node.get("state") or {}).get("name"),
    }


def relationships(node: dict) -> dict:
    """Parent, children, relations and attachment links for one issue.

    `direction` says which way a relation points, because Linear stores each one
    twice and the two sides do not mean the same thing: "outgoing" is this issue
    <type> the other, "incoming" is the other <type> this issue. Inverting the
    type name instead would be wrong for the symmetric types (duplicate,
    similar), so the direction is reported rather than folded into the name.
    """
    related = []
    for relation in nodes((node or {}).get("relations")):
        other = _issue_ref(relation.get("relatedIssue"))
        if other:
            related.append({"type": relation.get("type"), "direction": "outgoing", **other})
    for relation in nodes((node or {}).get("inverseRelations")):
        other = _issue_ref(relation.get("issue"))
        if other:
            related.append({"type": relation.get("type"), "direction": "incoming", **other})

    return {
        "parent": _issue_ref((node or {}).get("parent")),
        "children": [ref for ref in (_issue_ref(c) for c in nodes((node or {}).get("children"))) if ref],
        "related": related,
        # Linear's Links panel. The GitHub integration files every commit and PR
        # here too, so this list is usually long and mostly not documents.
        "links": [
            {"title": a.get("title"), "url": a.get("url"), "subtitle": a.get("subtitle")}
            for a in nodes((node or {}).get("attachments"))
            if a.get("url")
        ],
    }
