with open('gui/viewport_3d.py', 'r', encoding='utf-8') as f:
    text = f.read()

bad_block = '''        if hasattr(self, "component_engine") and self.component_engine:
            self.component_engine.register_component(
                component_id=comp_id,
                macro_number="1003",
                name="Stiffeners (1003)",
                primary_id=m_id,
                secondary_ids=[],
                symbol_id=symbol_obj["id"],
                child_ids=[o["id"] for o in created if o["type"] != "COMPONENT_SYMBOL"],
                parameters=params,
                status="VALID"
            )
'''

# Remove bad block from create_splice_connection
assert bad_block in text
text = text.replace(bad_block, '', 1)

# Add registration to create_stiffener_connection
stiff_target = '        created = plates + welds + [symbol_obj]\n        self.scene_objects.extend(created)'
stiff_addition = '''\n        if hasattr(self, "component_engine") and self.component_engine:
            self.component_engine.register_component(
                component_id=comp_id,
                macro_number="1003",
                name="Stiffeners (1003)",
                primary_id=m_id,
                secondary_ids=[],
                symbol_id=symbol_obj["id"],
                child_ids=[o["id"] for o in created if o["type"] != "COMPONENT_SYMBOL"],
                parameters=params,
                status="VALID"
            )'''

assert stiff_target in text
text = text.replace(stiff_target, stiff_target + stiff_addition, 1)

with open('gui/viewport_3d.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('Fixed splice and stiffener registration!')
