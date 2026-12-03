
from app.config import MAX_CONTEXT_CHARACTERS


def build_context(search_results):

    context_parts = []

    source_map = {}

    total_characters = 0

    for result in search_results:

        source_id = f"S{len(source_map) + 1}"

        context = (
            f"Source ID: {source_id}\n"
            f"Title: {result['title']}\n"
            f"Filename: {result['filename']}\n"
            f"Page: {result['page_number']}\n"
            f"Content:\n{result['text']}\n"
        )

        if (
            total_characters + len(context) + 2
            > MAX_CONTEXT_CHARACTERS
        ):
            break

        context_parts.append(context)

        source_map[source_id] = result

        total_characters += len(context) + 2

    return (
        "\n\n".join(context_parts),
        source_map
    )
