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


def find_closed_entry(table, identifier):
    open_scope_names = [scope["name"] for scope in table["open_scopes"]]

    for entry in table["all_entries"]:
        if entry["identifier"] == identifier and entry["scope"] not in open_scope_names:
            return entry

    return None


def display_symbol_table(table):
    print("\nSYMBOL TABLE")

    scope_names = []
    for entry in table["all_entries"]:
        if entry["scope"] not in scope_names:
            scope_names.append(entry["scope"])

    for scope_name in scope_names:
        print("\n" + scope_name)

        for entry in table["all_entries"]:
            if entry["scope"] == scope_name:
                if entry["type"] == "function":
                    count = entry["parameter_count"]
                    type_text = f"function, {count} param" if count == 1 else f"function, {count} params"
                else:
                    type_text = entry["type"]

                print(f"    {entry['identifier']:<10} {type_text}")