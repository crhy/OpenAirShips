import bpy,json
report={'collections':[], 'objects':[]}
for c in bpy.data.collections:
    report['collections'].append({'name':c.name,'children':[x.name for x in c.children],'objects':[o.name for o in c.objects],'hidden':c.hide_viewport})
for o in bpy.data.objects:
    report['objects'].append({'name':o.name,'type':o.type,'collections':[c.name for c in o.users_collection]})
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/test_object_audit.json','w') as f:json.dump(report,f,indent=2)
