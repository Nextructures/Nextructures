with open('core/connection_engine.py', 'r', encoding='utf-8') as f:
    c = f.read()

target = 'return self._regenerate_splice(rec, primary_obj, sec_obj, scene_objects)'
addition = '\n        elif macro == "1003":\n            return self._regenerate_stiffeners(rec, primary_obj, scene_objects)'
if target in c:
    c = c.replace(target, target + addition, 1)
    with open('core/connection_engine.py', 'w', encoding='utf-8') as f:
        f.write(c)
    print('Inserted 1003 successfully!')
else:
    print('Target not found')
