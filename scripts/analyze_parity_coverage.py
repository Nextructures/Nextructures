import json
from collections import defaultdict

def main():
    with open('scripts/tekla_2022_api_reflection.json', 'r', encoding='utf-8-sig') as f:
        data = json.load(f)

    for dll_name, dll_info in data.items():
        total = dll_info.get('TotalTypes', 0)
        c_count = dll_info.get('ClassCount', 0)
        e_count = dll_info.get('EnumCount', 0)
        i_count = dll_info.get('InterfaceCount', 0)
        print(f"\n==========================================")
        print(f"=== {dll_name} (Total: {total} | Classes: {c_count} | Enums: {e_count} | Interfaces: {i_count}) ===")
        print(f"==========================================")
        
        # Categorize classes by namespace prefix or category
        classes = dll_info.get('Classes', [])
        categories = defaultdict(list)
        for c in classes:
            name = c.get('Name', '')
            parts = name.split('.')
            if len(parts) > 1:
                ns = '.'.join(parts[:-1])
            else:
                ns = 'Root'
            categories[ns].append(c)
        
        for ns, clist in sorted(categories.items(), key=lambda x: -len(x[1])):
            print(f"  [{ns}] ({len(clist)} classes)")
            class_names = [c['Name'].split('.')[-1] for c in clist]
            print(f"    Classes: {', '.join(class_names[:15])}")
            if len(class_names) > 15:
                print(f"    ... and {len(class_names) - 15} more")

if __name__ == '__main__':
    main()
