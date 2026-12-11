def create_symbol_table():
    return {
        "open_scopes": [],
        "all_entries": []
    }


def open_scope(table, scope_name):
    table["open_scopes"].append({
        "name": scope_name,
        "entries": {}
    })


def close_scope(table):
    table["open_scopes"].pop()


def current_scope_name(table):
    return table["open_scopes"][-1]["name"]


def add_entry(table, identifier, entry_type, parameter_count=None):
    current_scope = table["open_scopes"][-1]

    if identifier in current_scope["entries"]:
        return None

    entry = {
        "identifier": identifier,
        "type": entry_type,
        "scope": current_scope["name"],
        "parameter_count": parameter_count
    }

    current_scope["entries"][identifier] = entry
    table["all_entries"].append(entry)

    return entry


def find_entry(table, identifier):
    for scope in reversed(table["open_scopes"]):
        if identifier in scope["entries"]:
            return scope["entries"][identifier]

    return None


def display_symbol_table(table):
    print("\nSYMBOL TABLE")
    print("-" * 65)
    print(f"{'Identifier':<15} {'Type':<20} {'Scope':<30}")
    print("-" * 65)

    for entry in table["all_entries"]:
        if entry["type"] == "function":
            type_text = f"function ({entry['parameter_count']} params)"
        else:
            type_text = entry["type"]

        print(f"{entry['identifier']:<15} {type_text:<20} {entry['scope']:<30}")

    print("-" * 65)