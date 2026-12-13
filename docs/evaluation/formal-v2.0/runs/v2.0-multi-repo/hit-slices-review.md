# Prisk 真实 PR 命中 (`Hit`) 代码切片透明审阅清单

> 本文件直接汇总真实隔离开源 PR 批跑中 **36 条活跃规则** 触发的 `Hit` 告警与代码切片，用于直观核查哪些告警是高价值复核信号、哪些属于机械误报或高频噪音，并作为误报收敛与案例核验的透明依据。

- 统计口径：`research_only = True`
- 触发规则数：`23` 条
- 真实 `Hit` 总条目数：`403` 条

## 1. 触发规则分布速览

| Rule ID | 阵营 | 命中条目数 | 涉及 PR 数 | 队列分布 |
| :--- | :--- | :---: | :---: | :--- |
| `code.deep_control_flow` | `code_smell` | 107 | 27 | `defectdojo_random`: 43, `defectdojo_targeted`: 40, `inventree_random`: 8, `inventree_targeted`: 7, `netbox_random`: 9 |
| `workflow.test_collaboration_gap` | `breaking_impact` | 73 | 73 | `defectdojo_random`: 9, `defectdojo_targeted`: 4, `inventree_random`: 21, `inventree_targeted`: 3, `netbox_random`: 28, `netbox_targeted`: 8 |
| `code.swallowed_exception` | `code_smell` | 42 | 15 | `defectdojo_random`: 2, `defectdojo_targeted`: 1, `inventree_random`: 23, `inventree_targeted`: 13, `netbox_random`: 2, `netbox_targeted`: 1 |
| `code.unmanaged_open` | `code_smell` | 38 | 15 | `defectdojo_random`: 35, `defectdojo_targeted`: 3 |
| `auth.drf_queryset_scope_tighten_bypassed` | `backend_contract` | 25 | 1 | `defectdojo_targeted`: 25 |
| `data.django_destructive_migration` | `breaking_impact` | 19 | 9 | `defectdojo_random`: 5, `defectdojo_targeted`: 2, `inventree_random`: 2, `inventree_targeted`: 3, `netbox_random`: 1, `netbox_targeted`: 6 |
| `data.django_signal_receiver_leak` | `backend_contract` | 17 | 6 | `defectdojo_random`: 12, `inventree_targeted`: 1, `netbox_random`: 2, `netbox_targeted`: 2 |
| `code.global_mutable_state` | `code_smell` | 14 | 11 | `defectdojo_random`: 3, `defectdojo_targeted`: 1, `inventree_random`: 2, `inventree_targeted`: 6, `netbox_random`: 1, `netbox_targeted`: 1 |
| `data.django_unique_constraint_added` | `breaking_impact` | 14 | 8 | `defectdojo_targeted`: 2, `inventree_random`: 6, `inventree_targeted`: 4, `netbox_random`: 2 |
| `code.bare_exception` | `code_smell` | 13 | 6 | `defectdojo_random`: 2, `inventree_random`: 10, `inventree_targeted`: 1 |
| `api.drf_serializer_fields_all_exposed` | `backend_contract` | 7 | 5 | `defectdojo_random`: 5, `defectdojo_targeted`: 2 |
| `api.drf_viewset_action_changed` | `backend_contract` | 6 | 3 | `defectdojo_random`: 3, `netbox_random`: 2, `netbox_targeted`: 1 |
| `api.django_url_pattern_changed` | `backend_contract` | 5 | 4 | `inventree_random`: 1, `inventree_targeted`: 3, `netbox_random`: 1 |
| `code.mutable_default_argument` | `code_smell` | 4 | 3 | `defectdojo_random`: 1, `inventree_random`: 3 |
| `auth.drf_permission_decorator_removed` | `backend_contract` | 3 | 1 | `defectdojo_targeted`: 3 |
| `data.django_irreversible_migration` | `breaking_impact` | 3 | 2 | `defectdojo_targeted`: 2, `netbox_targeted`: 1 |
| `data.django_non_null_constraint_tightened` | `breaking_impact` | 3 | 3 | `inventree_random`: 1, `netbox_random`: 1, `netbox_targeted`: 1 |
| `api.drf_public_parameter_removed` | `backend_contract` | 2 | 2 | `defectdojo_targeted`: 1, `netbox_random`: 1 |
| `code.http_request_without_timeout` | `code_smell` | 2 | 2 | `inventree_random`: 1, `netbox_random`: 1 |
| `data.django_field_rename_without_db_column` | `breaking_impact` | 2 | 2 | `defectdojo_random`: 1, `defectdojo_targeted`: 1 |
| `data.django_raw_sql_execution` | `backend_contract` | 2 | 2 | `netbox_targeted`: 2 |
| `api.drf_public_parameter_added` | `backend_contract` | 1 | 1 | `inventree_random`: 1 |
| `auth.django_csrf_exempt_added` | `backend_contract` | 1 | 1 | `defectdojo_random`: 1 |

## 2. 逐规则真实命中切片明细

### `code.deep_control_flow` (`code_smell` · 107 条 / 27 PR)

1. **[netbox-community/netbox#5924](https://github.com/netbox-community/netbox/pull/5924)** (`netbox_random`) — `netbox/netbox/views/generic.py:787`
   - PR 标题：Fixes #5913: Improve change logging
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for obj in self.queryset.filter(pk__in=form.cleaned_data['pk']):
   
                               # Take a snapshot of change-logged models
                               if hasattr(obj, 'snapshot'):
                                   obj.snapshot()
   
                               # Update standard fields. If a field is listed in _nullify, delete its value.
                               for name in standard_fields:
   
                                   try:
                                       mo
   ... (truncated)
   ```
2. **[netbox-community/netbox#5924](https://github.com/netbox-community/netbox/pull/5924)** (`netbox_random`) — `netbox/netbox/views/generic.py:788`
   - PR 标题：Fixes #5913: Improve change logging
   - 提示：控制流 if 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if hasattr(obj, 'snapshot'):
                                   obj.snapshot()
   ```
3. **[netbox-community/netbox#5924](https://github.com/netbox-community/netbox/pull/5924)** (`netbox_random`) — `netbox/netbox/views/generic.py:918`
   - PR 标题：Fixes #5913: Improve change logging
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for obj in selected_objects:
   
                               # Take a snapshot of change-logged models
                               if hasattr(obj, 'snapshot'):
                                   obj.snapshot()
   
                               find = form.cleaned_data['find']
                               replace = form.cleaned_data['replace']
                               if form.cleaned_data['use_regex']:
                                   try:
                                       obj.new_nam
   ... (truncated)
   ```
4. **[netbox-community/netbox#5924](https://github.com/netbox-community/netbox/pull/5924)** (`netbox_random`) — `netbox/netbox/views/generic.py:920`
   - PR 标题：Fixes #5913: Improve change logging
   - 提示：控制流 if 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if hasattr(obj, 'snapshot'):
                                   obj.snapshot()
   ```
5. **[netbox-community/netbox#5924](https://github.com/netbox-community/netbox/pull/5924)** (`netbox_random`) — `netbox/netbox/views/generic.py:1015`
   - PR 标题：Fixes #5913: Improve change logging
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if hasattr(obj, 'snapshot'):
                               obj.snapshot()
   ```
6. **[netbox-community/netbox#10096](https://github.com/netbox-community/netbox/pull/10096)** (`netbox_random`) — `netbox/netbox/views/generic/utils.py:9`
   - PR 标题：Fixes #6454 - Adds warning for prerequisite models
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if not prereq.objects.exists():
                           return prereq
   ```
7. **[netbox-community/netbox#19795](https://github.com/netbox-community/netbox/pull/19795)** (`netbox_random`) — `netbox/netbox/views/generic/bulk_views.py:791`
   - PR 标题：Closes #19231: Add bulk renaming support for all models
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if '_apply' in request.POST:
                               for obj in selected_objects:
                                   setattr(obj, self.field_name, obj.new_name)
                                   obj.save()
   
                               # Enforce constrained permissions
                               if self.queryset.filter(pk__in=renamed_pks).count() != len(selected_objects):
                                   raise PermissionsViolation
   
                               messages.success(
   ... (truncated)
   ```
8. **[netbox-community/netbox#19795](https://github.com/netbox-community/netbox/pull/19795)** (`netbox_random`) — `netbox/netbox/views/generic/bulk_views.py:791`
   - PR 标题：Closes #19231: Add bulk renaming support for all models
   - 提示：控制流 for 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for obj in selected_objects:
                                   setattr(obj, self.field_name, obj.new_name)
                                   obj.save()
   ```
9. **[netbox-community/netbox#19908](https://github.com/netbox-community/netbox/pull/19908)** (`netbox_random`) — `netbox/netbox/views/generic/bulk_views.py:950`
   - PR 标题：Closes #19713: Enable recording user messages in the change log
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for obj in queryset:
   
                               # Take a snapshot of change-logged models
                               if hasattr(obj, 'snapshot'):
                                   obj.snapshot()
   
                               # Attach the changelog message (if any) to the object
                               obj._changelog_message = form.cleaned_data.get('changelog_message')
   
                               # Delete the object
                               obj.delete()
   ```
10. **[DefectDojo/django-DefectDojo#3529](https://github.com/DefectDojo/django-DefectDojo/pull/3529)** (`defectdojo_random`) — `dojo/finding/views.py:1848`
   - PR 标题：risk acceptance: enhance!
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if form.cleaned_data['risk_accept']:
                               if not finding.test.engagement.product.enable_simple_risk_acceptance:
                                   skipped_risk_accept_count += 1
                               else:
                                   ra_helper.simple_risk_accept(finding)
                           elif form.cleaned_data['risk_unaccept']:
                               ra_helper.risk_unaccept(finding)
   ```
11. **[DefectDojo/django-DefectDojo#3529](https://github.com/DefectDojo/django-DefectDojo/pull/3529)** (`defectdojo_random`) — `dojo/finding/views.py:1848`
   - PR 标题：risk acceptance: enhance!
   - 提示：控制流 if 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if not finding.test.engagement.product.enable_simple_risk_acceptance:
                                   skipped_risk_accept_count += 1
                               else:
                                   ra_helper.simple_risk_accept(finding)
   ```
12. **[DefectDojo/django-DefectDojo#3529](https://github.com/DefectDojo/django-DefectDojo/pull/3529)** (`defectdojo_random`) — `dojo/finding/views.py:1853`
   - PR 标题：risk acceptance: enhance!
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   elif form.cleaned_data['risk_unaccept']:
                               ra_helper.risk_unaccept(finding)
   ```
13. **[DefectDojo/django-DefectDojo#3529](https://github.com/DefectDojo/django-DefectDojo/pull/3529)** (`defectdojo_random`) — `dojo/jira_link/views.py:117`
   - PR 标题：risk acceptance: enhance!
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if finding.active == resolved:
                           if finding.active:
                               if jira_instance and resolution['name'] in jira_instance.accepted_resolutions:
                                   finding.active = False
                                   finding.mitigated = None
                                   finding.is_Mitigated = False
                                   finding.false_p = False
                                   assignee = parsed['issue']['fields'].g
   ... (truncated)
   ```
14. **[DefectDojo/django-DefectDojo#3529](https://github.com/DefectDojo/django-DefectDojo/pull/3529)** (`defectdojo_random`) — `dojo/jira_link/views.py:117`
   - PR 标题：risk acceptance: enhance!
   - 提示：控制流 if 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if finding.active:
                               if jira_instance and resolution['name'] in jira_instance.accepted_resolutions:
                                   finding.active = False
                                   finding.mitigated = None
                                   finding.is_Mitigated = False
                                   finding.false_p = False
                                   assignee = parsed['issue']['fields'].get('assignee')
                                   assignee
   ... (truncated)
   ```
15. **[DefectDojo/django-DefectDojo#3572](https://github.com/DefectDojo/django-DefectDojo/pull/3572)** (`defectdojo_random`) — `dojo/api_v2/serializers.py:1414`
   - PR 标题：Add the close_old_findings parameter also to reimport API
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for status in endpoint_status:
                               status.mitigated_by = self.context['request'].user
                               status.mitigated_time = timezone.now()
                               status.mitigated = True
                               status.last_modified = timezone.now()
                               status.save()
   ```
16. **[DefectDojo/django-DefectDojo#3572](https://github.com/DefectDojo/django-DefectDojo/pull/3572)** (`defectdojo_random`) — `dojo/test/views.py:846`
   - PR 标题：Add the close_old_findings parameter also to reimport API
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for finding_id in to_mitigate:
                           finding = Finding.objects.get(id=finding_id)
                           if not finding.mitigated or not finding.is_Mitigated:
                               finding.mitigated = scan_date_time
                               finding.is_Mitigated = True
                               finding.mitigated_by = request.user
                               finding.active = False
   
                               finding.save()
   ... (truncated)
   ```
17. **[DefectDojo/django-DefectDojo#3572](https://github.com/DefectDojo/django-DefectDojo/pull/3572)** (`defectdojo_random`) — `dojo/test/views.py:848`
   - PR 标题：Add the close_old_findings parameter also to reimport API
   - 提示：控制流 if 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if not finding.mitigated or not finding.is_Mitigated:
                               finding.mitigated = scan_date_time
                               finding.is_Mitigated = True
                               finding.mitigated_by = request.user
                               finding.active = False
   
                               finding.save()
                               note = Notes(entry="Mitigated by %s re-upload." % scan_type,
                                           author=request.user
   ... (truncated)
   ```
18. **[DefectDojo/django-DefectDojo#3572](https://github.com/DefectDojo/django-DefectDojo/pull/3572)** (`defectdojo_random`) — `dojo/test/views.py:863`
   - PR 标题：Add the close_old_findings parameter also to reimport API
   - 提示：控制流 for 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for status in endpoint_status:
                                   status.mitigated_by = request.user
                                   status.mitigated_time = timezone.now()
                                   status.mitigated = True
                                   status.last_modified = timezone.now()
                                   status.save()
   ```
19. **[DefectDojo/django-DefectDojo#3578](https://github.com/DefectDojo/django-DefectDojo/pull/3578)** (`defectdojo_random`) — `dojo/product/views.py:710`
   - PR 标题：Component enhancements
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if github_pkey.git_conf is not None and github_pkey.git_project:
                           github_pkey.product = product
                           github_pkey.save()
                           messages.add_message(request,
                                                messages.SUCCESS,
                                                'GitHub information added successfully.',
                                                extra_tags='alert-success')
                           # Create appropri
   ... (truncated)
   ```
20. **[DefectDojo/django-DefectDojo#3578](https://github.com/DefectDojo/django-DefectDojo/pull/3578)** (`defectdojo_random`) — `dojo/product/views.py:718`
   - PR 标题：Component enhancements
   - 提示：控制流 try 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   try:
                               g = Github(github_pkey.git_conf.api_key)
                               repo = g.get_repo(github_pkey.git_project)
                               repo.create_label(name="security", color="FF0000",
                                                 description="This label is automatically applied to all issues created by DefectDojo")
                               repo.create_label(name="security / info", color="00FEFC",
   ... (truncated)
   ```
21. **[DefectDojo/django-DefectDojo#3578](https://github.com/DefectDojo/django-DefectDojo/pull/3578)** (`defectdojo_random`) — `dojo/product/views.py:1222`
   - PR 标题：Component enhancements
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if new_jira_issue_key:
                           logger.debug(
                               'finding has no jira issue yet, but jira issue specified in request. trying to link.')
                           jira_helper.finding_link_jira(request, new_finding, new_jira_issue_key)
                           jira_message = 'Linked a JIRA issue successfully.'
   ```
22. **[DefectDojo/django-DefectDojo#3602](https://github.com/DefectDojo/django-DefectDojo/pull/3602)** (`defectdojo_random`) — `dojo/tools/scout_suite/parser.py:50`
   - PR 标题：ScoutSuite parser
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if finding["items"]:
                               description_text = ""
                               for name in finding["items"]:
                                   description_text = description_text + "**Location:** " + name + "\n\n---\n"
                                   description_text = description_text + "\n"
                                   key = name.split('.')
                                   i = 1
                                   lookup = service_item
   ... (truncated)
   ```
23. **[DefectDojo/django-DefectDojo#3602](https://github.com/DefectDojo/django-DefectDojo/pull/3602)** (`defectdojo_random`) — `dojo/tools/scout_suite/parser.py:52`
   - PR 标题：ScoutSuite parser
   - 提示：控制流 for 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for name in finding["items"]:
                                   description_text = description_text + "**Location:** " + name + "\n\n---\n"
                                   description_text = description_text + "\n"
                                   key = name.split('.')
                                   i = 1
                                   lookup = service_item
                                   while i < len(key):
                                       if key[i] in lookup:
   ... (truncated)
   ```
24. **[DefectDojo/django-DefectDojo#3602](https://github.com/DefectDojo/django-DefectDojo/pull/3602)** (`defectdojo_random`) — `dojo/tools/scout_suite/parser.py:58`
   - PR 标题：ScoutSuite parser
   - 提示：控制流 while 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   while i < len(key):
                                       if key[i] in lookup:
                                           if (type(lookup[key[i]]) is dict):
                                               lookup = lookup[key[i]]
                                               if (key[i - 1] == "security_groups" or key[i - 1] == "PolicyDocument"):
                                                   break
                                       i = i + 1
   ```
25. **[DefectDojo/django-DefectDojo#3602](https://github.com/DefectDojo/django-DefectDojo/pull/3602)** (`defectdojo_random`) — `dojo/tools/scout_suite/parser.py:59`
   - PR 标题：ScoutSuite parser
   - 提示：控制流 if 的记录的嵌套深度为 8，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if key[i] in lookup:
                                           if (type(lookup[key[i]]) is dict):
                                               lookup = lookup[key[i]]
                                               if (key[i - 1] == "security_groups" or key[i - 1] == "PolicyDocument"):
                                                   break
   ```
26. **[DefectDojo/django-DefectDojo#3602](https://github.com/DefectDojo/django-DefectDojo/pull/3602)** (`defectdojo_random`) — `dojo/tools/scout_suite/parser.py:60`
   - PR 标题：ScoutSuite parser
   - 提示：控制流 if 的记录的嵌套深度为 9，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if (type(lookup[key[i]]) is dict):
                                               lookup = lookup[key[i]]
                                               if (key[i - 1] == "security_groups" or key[i - 1] == "PolicyDocument"):
                                                   break
   ```
27. **[DefectDojo/django-DefectDojo#3602](https://github.com/DefectDojo/django-DefectDojo/pull/3602)** (`defectdojo_random`) — `dojo/tools/scout_suite/parser.py:62`
   - PR 标题：ScoutSuite parser
   - 提示：控制流 if 的记录的嵌套深度为 10，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if (key[i - 1] == "security_groups" or key[i - 1] == "PolicyDocument"):
                                                   break
   ```
28. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `dojo/tools/dependency_check/parser.py:287`
   - PR 标题：Dependency Check parser.py update
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if vulnerability:
                               finding = self.get_finding_from_vulnerability(dependency, None, vulnerability, test, namespace)
                               if scan_date:
                                   finding.date = scan_date
                               self.add_finding(finding, dupes)
   
                               relatedDependencies = dependency.find(namespace + 'relatedDependencies')
                               if relatedDependencies:
   ... (truncated)
   ```
29. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `dojo/tools/dependency_check/parser.py:288`
   - PR 标题：Dependency Check parser.py update
   - 提示：控制流 if 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if relatedDependencies:
                                   for relatedDependency in relatedDependencies.findall(namespace + 'relatedDependency'):
                                       finding = self.get_finding_from_vulnerability(dependency, relatedDependency, vulnerability, test, namespace)
                                       if finding:  # could be None
                                           if scan_date:
                                               finding.date = scan_date
   ... (truncated)
   ```
30. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `dojo/tools/dependency_check/parser.py:289`
   - PR 标题：Dependency Check parser.py update
   - 提示：控制流 for 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for relatedDependency in relatedDependencies.findall(namespace + 'relatedDependency'):
                                       finding = self.get_finding_from_vulnerability(dependency, relatedDependency, vulnerability, test, namespace)
                                       if finding:  # could be None
                                           if scan_date:
                                               finding.date = scan_date
                                           self.add_finding(fin
   ... (truncated)
   ```
31. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `dojo/tools/dependency_check/parser.py:291`
   - PR 标题：Dependency Check parser.py update
   - 提示：控制流 if 的记录的嵌套深度为 8，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if finding:  # could be None
                                           if scan_date:
                                               finding.date = scan_date
                                           self.add_finding(finding, dupes)
   ```
32. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `dojo/tools/dependency_check/parser.py:292`
   - PR 标题：Dependency Check parser.py update
   - 提示：控制流 if 的记录的嵌套深度为 9，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if scan_date:
                                               finding.date = scan_date
   ```
33. **[DefectDojo/django-DefectDojo#8659](https://github.com/DefectDojo/django-DefectDojo/pull/8659)** (`defectdojo_random`) — `dojo/utils.py:1929`
   - PR 标题：new notifications type: SLA breach combined (per product)
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if n.do_jira_sla_comment:
                               logger.info("Creating JIRA comment to notify of SLA breach information.")
                               jira_helper.add_simple_jira_comment(jira_instance, n.jira_issue, title)
   ```
34. **[DefectDojo/django-DefectDojo#8659](https://github.com/DefectDojo/django-DefectDojo/pull/8659)** (`defectdojo_random`) — `dojo/utils.py:2045`
   - PR 标题：new notifications type: SLA breach combined (per product)
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if not system_settings.enable_notify_sla_exponential_backoff or abs_sla_age == 1 or (abs_sla_age & (abs_sla_age - 1) == 0):
                           _add_notification(finding, 'breached')
                       else:
                           logger.info("Skipping notification as exponential backoff is enabled and the SLA is not a power of two")
   ```
35. **[DefectDojo/django-DefectDojo#9268](https://github.com/DefectDojo/django-DefectDojo/pull/9268)** (`defectdojo_random`) — `dojo/tools/trivy/parser.py:179`
   - PR 标题：:bug: None Type in cvss score in Trivy #9263
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if cvssclass is not None:
                               if cvssclass.get("V3Score") is not None:
                                   severity = self.convert_cvss_score(cvssclass.get("V3Score"))
                                   cvssv3 = dict(cvssclass).get("V3Vector")
                               elif cvssclass.get("V2Score") is not None:
                                   severity = self.convert_cvss_score(cvssclass.get("V2Score"))
                               else:
   ... (truncated)
   ```
36. **[DefectDojo/django-DefectDojo#9268](https://github.com/DefectDojo/django-DefectDojo/pull/9268)** (`defectdojo_random`) — `dojo/tools/trivy/parser.py:179`
   - PR 标题：:bug: None Type in cvss score in Trivy #9263
   - 提示：控制流 if 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if cvssclass.get("V3Score") is not None:
                                   severity = self.convert_cvss_score(cvssclass.get("V3Score"))
                                   cvssv3 = dict(cvssclass).get("V3Vector")
                               elif cvssclass.get("V2Score") is not None:
                                   severity = self.convert_cvss_score(cvssclass.get("V2Score"))
                               else:
                                   severity = self.convert_cvss_score(None)
   ```
37. **[DefectDojo/django-DefectDojo#9268](https://github.com/DefectDojo/django-DefectDojo/pull/9268)** (`defectdojo_random`) — `dojo/tools/trivy/parser.py:182`
   - PR 标题：:bug: None Type in cvss score in Trivy #9263
   - 提示：控制流 if 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   elif cvssclass.get("V2Score") is not None:
                                   severity = self.convert_cvss_score(cvssclass.get("V2Score"))
                               else:
                                   severity = self.convert_cvss_score(None)
   ```
38. **[DefectDojo/django-DefectDojo#12624](https://github.com/DefectDojo/django-DefectDojo/pull/12624)** (`defectdojo_random`) — `dojo/tools/mayhem/parser.py:237`
   - PR 标题：Mayhem SARIF support (new parser)
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if "byteOffset" in location["physicalLocation"]["region"]:
                           pass
                       else:
                           line = location["physicalLocation"]["region"]["startLine"]
   ```
39. **[DefectDojo/django-DefectDojo#12624](https://github.com/DefectDojo/django-DefectDojo/pull/12624)** (`defectdojo_random`) — `dojo/tools/mayhem/parser.py:289`
   - PR 标题：Mayhem SARIF support (new parser)
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if rule["properties"]["security-severity"].lower().capitalize() in {"Info", "Low", "Medium", "High", "Critical"}:
                           finding.severity = rule["properties"]["security-severity"].lower().capitalize()
                       else:
                           finding.severity = "Info"
   ```
40. **[DefectDojo/django-DefectDojo#12700](https://github.com/DefectDojo/django-DefectDojo/pull/12700)** (`defectdojo_random`) — `dojo/management/commands/import_all_unittest_scans.py:159`
   - PR 标题：add management command to import all unit test sample scans
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for attribute_name in dir(module):
                               attribute = getattr(module, attribute_name)
                               if isclass(attribute) and attribute_name.lower() == module_name.replace("_", "") + "parser":
                                   logger.debug(f"Loading {module_name} parser")
                                   scan_dir = Path("unittests") / "scans" / module_name
                                   for scan_file in scan_dir.glob("*.json"):
   ... (truncated)
   ```
   *(其余 67 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `workflow.test_collaboration_gap` (`breaking_impact` · 73 条 / 73 PR)

1. **[netbox-community/netbox#5634](https://github.com/netbox-community/netbox/pull/5634)** (`netbox_random`) — `netbox/dcim/choices.py:876`
   - PR 标题：Add choices for GG45 and TERA connectors and Cat7a/Cat8 cables
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
2. **[netbox-community/netbox#5704](https://github.com/netbox-community/netbox/pull/5704)** (`netbox_random`) — `netbox/utilities/forms/fields.py:8`
   - PR 标题：Fixes: #5315 - Make "null_option" on DynamicModelChoiceField also null the value on the model.
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
3. **[netbox-community/netbox#5896](https://github.com/netbox-community/netbox/pull/5896)** (`netbox_random`) — `netbox/ipam/tables.py:40`
   - PR 标题：Fixes #5703: populate vrf and tenant fields when adding ip address
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
4. **[netbox-community/netbox#5928](https://github.com/netbox-community/netbox/pull/5928)** (`netbox_random`) — `netbox/ipam/tables.py:436`
   - PR 标题：Add IP action buttons to interface view
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
5. **[netbox-community/netbox#6028](https://github.com/netbox-community/netbox/pull/6028)** (`netbox_random`) — `netbox/dcim/forms.py:2100`
   - PR 标题：Closes #5736: Add Site as editable field in bulk editing of Device
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
6. **[netbox-community/netbox#6029](https://github.com/netbox-community/netbox/pull/6029)** (`netbox_random`) — `netbox/dcim/filters.py:1078`
   - PR 标题：Closes #6010: Avoid duplicate entries when searching for VC
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
7. **[netbox-community/netbox#9868](https://github.com/netbox-community/netbox/pull/9868)** (`netbox_random`) — `netbox/ipam/tables/ip.py:372`
   - PR 标题：Closes #9762: Add nat_outside to the IPAddress table
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
8. **[netbox-community/netbox#9911](https://github.com/netbox-community/netbox/pull/9911)** (`netbox_random`) — `netbox/dcim/forms/object_import.py:149`
   - PR 标题：Fixes #9906 import/export front/rearport color field for module- and device-types
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
9. **[netbox-community/netbox#9982](https://github.com/netbox-community/netbox/pull/9982)** (`netbox_random`) — `netbox/dcim/choices.py:817`
   - PR 标题：Closes #8595: Added new PON interface types
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
10. **[netbox-community/netbox#10097](https://github.com/netbox-community/netbox/pull/10097)** (`netbox_random`) — `netbox/ipam/tables/l2vpn.py:36`
   - PR 标题：Fix for #10059 - add identifier to L2VPN table
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
11. **[netbox-community/netbox#10101](https://github.com/netbox-community/netbox/pull/10101)** (`netbox_random`) — `netbox/dcim/tables/template_code.py:241`
   - PR 标题：#10037 add Child Interface to context menu
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
12. **[netbox-community/netbox#10114](https://github.com/netbox-community/netbox/pull/10114)** (`netbox_random`) — `netbox/ipam/models/ip.py:38`
   - PR 标题：Fixes #10109: Fix available prefixes calculation for container prefixes in the global table
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
13. **[netbox-community/netbox#10116](https://github.com/netbox-community/netbox/pull/10116)** (`netbox_random`) — `netbox/dcim/choices.py:793`
   - PR 标题：#9935 add new wireless choices for interfaces
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
14. **[netbox-community/netbox#14668](https://github.com/netbox-community/netbox/pull/14668)** (`netbox_random`) — `netbox/extras/webhooks_worker.py:1`
   - PR 标题：Closes #14658: Remove backward compatibility for process_webhook()
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。这些生产代码变更的新增行数为 0，删除行数大于 0，记为 code_removal。行数不能区分死代码删除和功能下线。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
15. **[netbox-community/netbox#14669](https://github.com/netbox-community/netbox/pull/14669)** (`netbox_random`) — `netbox/extras/plugins/__init__.py:1`
   - PR 标题：Closes #14092: Remove backward compatibility for importing `extras.plugins`
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。这些生产代码变更的新增行数为 0，删除行数大于 0，记为 code_removal。行数不能区分死代码删除和功能下线。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
16. **[netbox-community/netbox#14670](https://github.com/netbox-community/netbox/pull/14670)** (`netbox_random`) — `netbox/netbox/views/generic/mixins.py:1`
   - PR 标题：Closes #14657: Remove backward compatibility for old permissions mapping under ActionsMixin
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
17. **[netbox-community/netbox#14704](https://github.com/netbox-community/netbox/pull/14704)** (`netbox_random`) — `netbox/vpn/choices.py:41`
   - PR 标题：Fixes #14663: Fix terminating to a VM interface when creating a new tunnel
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
18. **[netbox-community/netbox#14751](https://github.com/netbox-community/netbox/pull/14751)** (`netbox_random`) — `netbox/dcim/models/device_components.py:1118`
   - PR 标题：Fixes #14749: Remove errant translation wrapper from DeviceBay installed_device
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
19. **[netbox-community/netbox#14807](https://github.com/netbox-community/netbox/pull/14807)** (`netbox_random`) — `netbox/extras/api/serializers.py:129`
   - PR 标题：Fixes #14778: Allow null values in CustomFieldSerializer object_type & choice_set fields
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
20. **[netbox-community/netbox#14893](https://github.com/netbox-community/netbox/pull/14893)** (`netbox_random`) — `netbox/extras/events.py:74`
   - PR 标题：Fixes #14892: Omit username when running report/script via command line
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
21. **[netbox-community/netbox#14894](https://github.com/netbox-community/netbox/pull/14894)** (`netbox_random`) — `netbox/vpn/forms/model_forms.py:144`
   - PR 标题：Fixes #14885: Add missing 'group' field to tunnel creation form
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
22. **[netbox-community/netbox#14895](https://github.com/netbox-community/netbox/pull/14895)** (`netbox_random`) — `netbox/core/api/serializers.py:39`
   - PR 标题：Fixes #14879: Include custom fields in REST API representation of data sources
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
23. **[netbox-community/netbox#14923](https://github.com/netbox-community/netbox/pull/14923)** (`netbox_random`) — `netbox/dcim/forms/bulk_import.py:1362`
   - PR 标题：14920 add help to status field in virtual device context import
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
24. **[netbox-community/netbox#19824](https://github.com/netbox-community/netbox/pull/19824)** (`netbox_random`) — `netbox/netbox/constants.py:47`
   - PR 标题：Closes #19739: Add a user preference for CSV delimiter in table exports
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
25. **[netbox-community/netbox#19847](https://github.com/netbox-community/netbox/pull/19847)** (`netbox_random`) — `netbox/dcim/forms/filtersets.py:1510`
   - PR 标题：Closes #19134: Allow negative values for interface TX power
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
26. **[netbox-community/netbox#19860](https://github.com/netbox-community/netbox/pull/19860)** (`netbox_random`) — `netbox/dcim/tables/devices.py:66`
   - PR 标题：Fixes #19839: Enable export of parent assignment for recursively nested objects
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
27. **[netbox-community/netbox#19873](https://github.com/netbox-community/netbox/pull/19873)** (`netbox_random`) — `netbox/extras/lookups.py:21`
   - PR 标题：Closes #18811: Match full-form IPv6 addresses in global search
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
28. **[netbox-community/netbox#19895](https://github.com/netbox-community/netbox/pull/19895)** (`netbox_random`) — `netbox/netbox/api/views.py:68`
   - PR 标题：Closes #19893: Include hostname in REST API status endpoint
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
29. **[netbox-community/netbox#6789](https://github.com/netbox-community/netbox/pull/6789)** (`netbox_targeted`) — `netbox/dcim/choices.py:344`
   - PR 标题：Add AC Hardwire option to PowerPortTypeChoices
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
30. **[netbox-community/netbox#7928](https://github.com/netbox-community/netbox/pull/7928)** (`netbox_targeted`) — `netbox/netbox/api/authentication.py:32`
   - PR 标题：Fix #7751: LDAP: Only get API user from ldap when FIND_GROUP_PERMS is on
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
31. **[netbox-community/netbox#11686](https://github.com/netbox-community/netbox/pull/11686)** (`netbox_targeted`) — `netbox/ipam/search.py:9`
   - PR 标题：Fixes #11685 - Include containing prefixes and aggregates when searching for IP addresses
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
32. **[netbox-community/netbox#12285](https://github.com/netbox-community/netbox/pull/12285)** (`netbox_targeted`) — `netbox/ipam/api/field_serializers.py:1`
   - PR 标题：12278 add ipaddressfield serializer for OpenAPI spectacular typing
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
33. **[netbox-community/netbox#16846](https://github.com/netbox-community/netbox/pull/16846)** (`netbox_targeted`) — `netbox/vpn/api/serializers_/crypto.py:53`
   - PR 标题：Fixes #16843: potential fix for IKE policy mode issue with version2
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
34. **[netbox-community/netbox#16976](https://github.com/netbox-community/netbox/pull/16976)** (`netbox_targeted`) — `netbox/virtualization/urls.py:1`
   - PR 标题：Closes #14861: Standardize URL path for virtual disks
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
35. **[netbox-community/netbox#19070](https://github.com/netbox-community/netbox/pull/19070)** (`netbox_targeted`) — `netbox/circuits/models/circuits.py:185`
   - PR 标题：Closes #17166: Remove obsolete `limit_choices_to` argument from ForeignKey & M2M fields
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。这些生产代码变更的新增行数为 0，删除行数大于 0，记为 code_removal。行数不能区分死代码删除和功能下线。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
36. **[netbox-community/netbox#19074](https://github.com/netbox-community/netbox/pull/19074)** (`netbox_targeted`) — `netbox/core/apps.py:22`
   - PR 标题：Closes #18191: Remove duplicate SQL indexes
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
37. **[DefectDojo/django-DefectDojo#3562](https://github.com/DefectDojo/django-DefectDojo/pull/3562)** (`defectdojo_random`) — `dojo/api_v2/serializers.py:8`
   - PR 标题：system settings through apiv2
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
38. **[DefectDojo/django-DefectDojo#6448](https://github.com/DefectDojo/django-DefectDojo/pull/6448)** (`defectdojo_random`) — `dojo/jira_link/helper.py:8`
   - PR 标题：Create a notification if the template does not exist
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
39. **[DefectDojo/django-DefectDojo#6456](https://github.com/DefectDojo/django-DefectDojo/pull/6456)** (`defectdojo_random`) — `dojo/jira_link/helper.py:459`
   - PR 标题：Fix bug with alert title link for JIRA creation
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
40. **[DefectDojo/django-DefectDojo#6493](https://github.com/DefectDojo/django-DefectDojo/pull/6493)** (`defectdojo_random`) — `dojo/management/commands/migrate_cve.py:1`
   - PR 标题：Management command to migrate CVEs to Vulnerability Ids
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
   *(其余 33 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `code.swallowed_exception` (`code_smell` · 42 条 / 15 PR)

1. **[netbox-community/netbox#14825](https://github.com/netbox-community/netbox/pull/14825)** (`netbox_random`) — `netbox/core/views.py:308`
   - PR 标题：14729 Move background tasks list from admin UI to Primary UI
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except NoSuchJobError:
                       pass
   ```
2. **[netbox-community/netbox#19939](https://github.com/netbox-community/netbox/pull/19939)** (`netbox_random`) — `netbox/core/models/object_types.py:30`
   - PR 标题：Closes #19924: Record model features on ObjectType
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except ObjectDoesNotExist:
                   pass
   ```
3. **[netbox-community/netbox#6730](https://github.com/netbox-community/netbox/pull/6730)** (`netbox_targeted`) — `netbox/netbox/authentication.py:164`
   - PR 标题：Remote groups via HTTP Headers
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except UserModel.DoesNotExist:
                   pass
   ```
4. **[DefectDojo/django-DefectDojo#9282](https://github.com/DefectDojo/django-DefectDojo/pull/9282)** (`defectdojo_random`) — `dojo/tools/hcl_appscan/parser.py:113`
   - PR 标题：:bug: HCL AppScan: Improve Robustness
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except UnboundLocalError:
                       pass
   ```
5. **[DefectDojo/django-DefectDojo#12751](https://github.com/DefectDojo/django-DefectDojo/pull/12751)** (`defectdojo_random`) — `dojo/utils.py:2694`
   - PR 标题：Add CVSS4 support
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (CVSSError, KeyError):
               pass
   ```
6. **[DefectDojo/django-DefectDojo#4188](https://github.com/DefectDojo/django-DefectDojo/pull/4188)** (`defectdojo_targeted`) — `dojo/unittests/test_migrations.py:44`
   - PR 标题：Add full support for using ports and userinfo in endpoints
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except FieldError:
               pass
   ```
7. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/part/templatetags/inventree_extras.py:159`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except AttributeError:
           # group is None
           pass
   ```
8. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/part/templatetags/inventree_extras.py:162`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except TypeError:
           # group.get_users returns None
           pass
   ```
9. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/stock/views.py:162`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except AttributeError:
                           pass
   ```
10. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/stock/views.py:241`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except AttributeError:
                       # No parent
                       pass
   ```
11. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/stock/views.py:1499`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except StockLocation.DoesNotExist:
                       pass
   ```
12. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/stock/views.py:1501`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except ValueError:
                       pass
   ```
13. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/stock/views.py:1540`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except AttributeError:
                       # No parent
                       pass
   ```
14. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/stock/views.py:1743`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except StockLocation.DoesNotExist:
               pass
   ```
15. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/stock/views.py:1745`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except ValueError:
               pass
   ```
16. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/users/apps.py:21`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (OperationalError, ProgrammingError):
               pass
   ```
17. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/users/models.py:465`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except Owner.DoesNotExist:
                   pass
   ```
18. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/users/models.py:478`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except Owner.DoesNotExist:
                       pass
   ```
19. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/users/models.py:493`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except Owner.DoesNotExist:
                       pass
   ```
20. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/api.py:69`
   - PR 标题：Label API
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (ValueError):
                   pass
   ```
21. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/api.py:225`
   - PR 标题：Label API
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (ValueError):
                   pass
   ```
22. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/apps.py:91`
   - PR 标题：Label API
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except:
                   pass
   ```
23. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/apps.py:167`
   - PR 标题：Label API
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except:
                   pass
   ```
24. **[inventree/InvenTree#1242](https://github.com/inventree/InvenTree/pull/1242)** (`inventree_random`) — `InvenTree/report/api.py:67`
   - PR 标题：Batch reports
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (ValueError):
                   pass
   ```
25. **[inventree/InvenTree#1270](https://github.com/inventree/InvenTree/pull/1270)** (`inventree_random`) — `InvenTree/report/apps.py:91`
   - PR 标题：Adds "report snippet" class allowing re-usable report snippets
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except:
                   pass
   ```
26. **[inventree/InvenTree#3267](https://github.com/inventree/InvenTree/pull/3267)** (`inventree_random`) — `InvenTree/InvenTree/models.py:182`
   - PR 标题：Reference fields
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except ValueError:
               pass
   ```
27. **[inventree/InvenTree#3267](https://github.com/inventree/InvenTree/pull/3267)** (`inventree_random`) — `InvenTree/InvenTree/models.py:297`
   - PR 标题：Reference fields
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except Exception:
               pass
   ```
28. **[inventree/InvenTree#9761](https://github.com/inventree/InvenTree/pull/9761)** (`inventree_random`) — `src/backend/InvenTree/plugin/base/supplier/helpers.py:79`
   - PR 标题：Supplier Mixin
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except part_models.PartParameterTemplate.DoesNotExist:
                   pass
   ```
29. **[inventree/InvenTree#9761](https://github.com/inventree/InvenTree/pull/9761)** (`inventree_random`) — `src/backend/InvenTree/plugin/base/supplier/mixins.py:176`
   - PR 标题：Supplier Mixin
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except ValidationError:
                   pass
   ```
30. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/api.py:107`
   - PR 标题：Manufacturer Parts
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except AttributeError:
               pass
   ```
31. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/api.py:112`
   - PR 标题：Manufacturer Parts
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except AttributeError:
               pass
   ```
32. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/api.py:117`
   - PR 标题：Manufacturer Parts
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except AttributeError:
               pass
   ```
33. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/models.py:356`
   - PR 标题：Manufacturer Parts
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except ManufacturerPart.DoesNotExist:
               pass
   ```
34. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/views.py:416`
   - PR 标题：Manufacturer Parts
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (ValueError, Company.DoesNotExist):
                   pass
   ```
35. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/views.py:422`
   - PR 标题：Manufacturer Parts
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (ValueError, Part.DoesNotExist):
                   pass
   ```
36. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/views.py:463`
   - PR 标题：Manufacturer Parts
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (ValueError, ManufacturerPart.DoesNotExist):
                   pass
   ```
37. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/views.py:491`
   - PR 标题：Manufacturer Parts
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (ValueError, ManufacturerPart.DoesNotExist):
                       pass
   ```
38. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/views.py:687`
   - PR 标题：Manufacturer Parts
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (ValueError, ManufacturerPart.DoesNotExist, Part.DoesNotExist, Company.DoesNotExist):
                   pass
   ```
39. **[inventree/InvenTree#2761](https://github.com/inventree/InvenTree/pull/2761)** (`inventree_targeted`) — `InvenTree/part/api.py:863`
   - PR 标题：Category parameters
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except AttributeError:
               pass
   ```
40. **[inventree/InvenTree#2761](https://github.com/inventree/InvenTree/pull/2761)** (`inventree_targeted`) — `InvenTree/part/api.py:1435`
   - PR 标题：Category parameters
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (ValueError, Part.DoesNotExist):
                   pass
   ```
   *(其余 2 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `code.unmanaged_open` (`code_smell` · 38 条 / 15 PR)

1. **[DefectDojo/django-DefectDojo#3427](https://github.com/DefectDojo/django-DefectDojo/pull/3427)** (`defectdojo_random`) — `dojo/unittests/tools/test_qualys_webapp_parser.py:38`
   - PR 标题：Allow marking Qualys WAS security weaknesses as findings.
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open(
               "dojo/unittests/scans/qualys_webapp/qualys_webapp_many_vuln.xml"
           )
   ```
2. **[DefectDojo/django-DefectDojo#3529](https://github.com/DefectDojo/django-DefectDojo/pull/3529)** (`defectdojo_random`) — `dojo/engagement/views.py:1243`
   - PR 标题：risk acceptance: enhance!
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open(settings.MEDIA_ROOT + "/" + risk_acceptance.path.name, mode='rb')
   ```
3. **[DefectDojo/django-DefectDojo#3566](https://github.com/DefectDojo/django-DefectDojo/pull/3566)** (`defectdojo_random`) — `dojo/unittests/test_rest_framework.py:328`
   - PR 标题：Add Arbitrary File Uploads
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open(str(path) + '/scans/acunetix/one_finding.xml')
   ```
4. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:13`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_no_vuln.json")
   ```
5. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:19`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_one_vuln.json")
   ```
6. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:25`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_multiple_vulns.json")
   ```
7. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:31`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_vuln_no_cvssscore.json")
   ```
8. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:37`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_one_vuln.json")
   ```
9. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:46`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_empty_reference.json")
   ```
10. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:54`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_missing_reference.json")
   ```
11. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:62`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_missing_cwe.json")
   ```
12. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:70`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_null_cwe.json")
   ```
13. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:78`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_empty_cwe.json")
   ```
14. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:86`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_severity_info.json")
   ```
15. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:94`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_severity_critical.json")
   ```
16. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:102`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_severity_high.json")
   ```
17. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:110`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_severity_medium.json")
   ```
18. **[DefectDojo/django-DefectDojo#3570](https://github.com/DefectDojo/django-DefectDojo/pull/3570)** (`defectdojo_random`) — `dojo/unittests/test_ossindex_devaudit_parser.py:118`
   - PR 标题：3520: Added OSSIndex Devaudit scanner import functionality
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/ossindex_devaudit_sample/ossindex_devaudit_severity_low.json")
   ```
19. **[DefectDojo/django-DefectDojo#3585](https://github.com/DefectDojo/django-DefectDojo/pull/3585)** (`defectdojo_random`) — `dojo/unittests/test_jfrogxray_parser.py:29`
   - PR 标题：Fix JFrog Xray JSON parser for CWE and CVSS v3 (#3597 fix)
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/jfrogxray/many_vulns2.json")
   ```
20. **[DefectDojo/django-DefectDojo#3610](https://github.com/DefectDojo/django-DefectDojo/pull/3610)** (`defectdojo_random`) — `dojo/unittests/test_scantist_parser.py:13`
   - PR 标题：Add Scantist Vulnerability Scan Parser
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/scantist/scantist-no-vuln.json")
   ```
21. **[DefectDojo/django-DefectDojo#3610](https://github.com/DefectDojo/django-DefectDojo/pull/3610)** (`defectdojo_random`) — `dojo/unittests/test_scantist_parser.py:18`
   - PR 标题：Add Scantist Vulnerability Scan Parser
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/scantist/scantist-one-vuln.json")
   ```
22. **[DefectDojo/django-DefectDojo#3610](https://github.com/DefectDojo/django-DefectDojo/pull/3610)** (`defectdojo_random`) — `dojo/unittests/test_scantist_parser.py:35`
   - PR 标题：Add Scantist Vulnerability Scan Parser
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/scantist/scantist-many-vuln.json")
   ```
23. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `unittests/tools/test_dependency_check_parser.py:22`
   - PR 标题：Dependency Check parser.py update
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/dependency_check/single_dependency_with_related_no_vulnerability.xml")
   ```
24. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `unittests/tools/test_dependency_check_parser.py:28`
   - PR 标题：Dependency Check parser.py update
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/dependency_check/single_vuln.xml")
   ```
25. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `unittests/tools/test_dependency_check_parser.py:46`
   - PR 标题：Dependency Check parser.py update
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/dependency_check/single_dependency_with_related_no_vulnerability.xml")
   ```
26. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `unittests/tools/test_dependency_check_parser.py:53`
   - PR 标题：Dependency Check parser.py update
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/dependency_check/multiple_vulnerabilities_has_multiple_findings.xml")
   ```
27. **[DefectDojo/django-DefectDojo#6439](https://github.com/DefectDojo/django-DefectDojo/pull/6439)** (`defectdojo_random`) — `unittests/tools/test_dependency_check_parser.py:272`
   - PR 标题：Dependency Check parser.py update
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/dependency_check/PR6439.xml")
   ```
28. **[DefectDojo/django-DefectDojo#6473](https://github.com/DefectDojo/django-DefectDojo/pull/6473)** (`defectdojo_random`) — `unittests/tools/test_sarif_parser.py:490`
   - PR 标题：Take SARIF severity and CVSS score from properties/security-severity
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open(path.join(path.dirname(__file__), "../scans/sarif/cxf-3.4.6.sarif"))
   ```
29. **[DefectDojo/django-DefectDojo#9067](https://github.com/DefectDojo/django-DefectDojo/pull/9067)** (`defectdojo_random`) — `unittests/tools/test_noseyparker_parser.py:9`
   - PR 标题：Nosey Parker Parser
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/noseyparker/noseyparker_zero_vul.jsonl")
   ```
30. **[DefectDojo/django-DefectDojo#9067](https://github.com/DefectDojo/django-DefectDojo/pull/9067)** (`defectdojo_random`) — `unittests/tools/test_noseyparker_parser.py:16`
   - PR 标题：Nosey Parker Parser
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/noseyparker/noseyparker_one_vul.jsonl")
   ```
31. **[DefectDojo/django-DefectDojo#9067](https://github.com/DefectDojo/django-DefectDojo/pull/9067)** (`defectdojo_random`) — `unittests/tools/test_noseyparker_parser.py:28`
   - PR 标题：Nosey Parker Parser
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/noseyparker/noseyparker_many_vul.jsonl")
   ```
32. **[DefectDojo/django-DefectDojo#9067](https://github.com/DefectDojo/django-DefectDojo/pull/9067)** (`defectdojo_random`) — `unittests/tools/test_noseyparker_parser.py:39`
   - PR 标题：Nosey Parker Parser
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/noseyparker/empty_with_error.json")
   ```
33. **[DefectDojo/django-DefectDojo#9268](https://github.com/DefectDojo/django-DefectDojo/pull/9268)** (`defectdojo_random`) — `unittests/tools/test_trivy_parser.py:214`
   - PR 标题：:bug: None Type in cvss score in Trivy #9263
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open(sample_path("issue_9263.json"))
   ```
34. **[DefectDojo/django-DefectDojo#9271](https://github.com/DefectDojo/django-DefectDojo/pull/9271)** (`defectdojo_random`) — `unittests/test_parsers.py:32`
   - PR 标题：Parser guideline updates
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open(doc_file)
   ```
35. **[DefectDojo/django-DefectDojo#9282](https://github.com/DefectDojo/django-DefectDojo/pull/9282)** (`defectdojo_random`) — `unittests/tools/test_hcl_appscan_parser.py:29`
   - PR 标题：:bug: HCL AppScan: Improve Robustness
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/hcl_appscan/issue_9279.xml")
   ```
36. **[DefectDojo/django-DefectDojo#4016](https://github.com/DefectDojo/django-DefectDojo/pull/4016)** (`defectdojo_targeted`) — `dojo/unittests/tools/test_checkmarx_osa_parser.py:13`
   - PR 标题：Add checkmarx OSA parser and cvss3 score. Make some fields optional
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open(report_filename)
   ```
37. **[DefectDojo/django-DefectDojo#4308](https://github.com/DefectDojo/django-DefectDojo/pull/4308)** (`defectdojo_targeted`) — `dojo/unittests/tools/test_acunetix_parser.py:128`
   - PR 标题：[Acunetix parser] Remove lxml, implements endpoints/date/CVSS vectors and requests 
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("dojo/unittests/scans/acunetix/XML_http_example_co_id_.xml")
   ```
38. **[DefectDojo/django-DefectDojo#6408](https://github.com/DefectDojo/django-DefectDojo/pull/6408)** (`defectdojo_targeted`) — `unittests/tools/test_semgrep_parser.py:98`
   - PR 标题：(feat) Semgrep parser cwe list support
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open("unittests/scans/semgrep/cwe_list.json")
   ```

### `auth.drf_queryset_scope_tighten_bypassed` (`backend_contract` · 25 条 / 1 PR)

1. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:208`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet RoleViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Role.objects.all().order_by('id')
   ```
2. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:312`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet GlobalRoleViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Global_Role.objects.all().order_by("id")
   ```
3. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:1509`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet JiraInstanceViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return JIRA_Instance.objects.all().order_by("id")
   ```
4. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:1576`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet SonarqubeIssueViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Sonarqube_Issue.objects.all().order_by("id")
   ```
5. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:1596`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet SonarqubeIssueTransitionViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Sonarqube_Issue_Transition.objects.all().order_by("id")
   ```
6. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2133`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet DevelopmentEnvironmentViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Development_Environment.objects.all().order_by("id")
   ```
7. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2354`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet TestTypesViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Test_Type.objects.all().order_by("id")
   ```
8. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2455`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet ToolConfigurationsViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Tool_Configuration.objects.all().order_by("id")
   ```
9. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2493`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet ToolTypesViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Tool_Type.objects.all().order_by("id")
   ```
10. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2507`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet RegulationsViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Regulation.objects.all().order_by("id")
   ```
11. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2529`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet UsersViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return User.objects.all().order_by("id")
   ```
12. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2577`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet UserContactInfoViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return UserContactInfo.objects.all().order_by("id")
   ```
13. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2717`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet LanguageTypeViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Language_Type.objects.all().order_by("id")
   ```
14. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2861`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet NoteTypeViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Note_Type.objects.all().order_by("id")
   ```
15. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:2885`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet NotesViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Notes.objects.all().order_by("id")
   ```
16. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3186`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet SystemSettingsViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return System_Settings.objects.all().order_by("id")
   ```
17. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3224`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet NotificationsViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Notifications.objects.all().order_by("id")
   ```
18. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3253`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet NetworkLocationsViewset 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Network_Locations.objects.all().order_by("id")
   ```
19. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3281`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet SLAConfigurationViewset 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return SLA_Configuration.objects.all().order_by("id")
   ```
20. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3297`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet QuestionnaireQuestionViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Question.objects.all().order_by("id")
   ```
21. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3313`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet QuestionnaireAnswerViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Answer.objects.all().order_by("id")
   ```
22. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3328`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet QuestionnaireGeneralSurveyViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return General_Survey.objects.all().order_by("id")
   ```
23. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3343`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet QuestionnaireEngagementSurveyViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Engagement_Survey.objects.all().order_by("id")
   ```
24. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3360`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet QuestionnaireAnsweredSurveyViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Answered_Survey.objects.all().order_by("id")
   ```
25. **[DefectDojo/django-DefectDojo#10543](https://github.com/DefectDojo/django-DefectDojo/pull/10543)** (`defectdojo_targeted`) — `dojo/api_v2/views.py:3374`
   - PR 标题：API: Convert `get_filterset` calls to `get_queryset`
   - 提示：ViewSet AnnouncementViewSet 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。
   ```python
   def get_queryset(self):
           return Announcement.objects.all().order_by("id")
   ```

### `data.django_destructive_migration` (`breaking_impact` · 19 条 / 9 PR)

1. **[netbox-community/netbox#19939](https://github.com/netbox-community/netbox/pull/19939)** (`netbox_random`) — `netbox/core/migrations/0018_concrete_objecttype.py:16`
   - PR 标题：Closes #19924: Record model features on ObjectType
   - 提示：迁移调用 DeleteModel。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.DeleteModel(
               name='ObjectType',
           )
   ```
2. **[netbox-community/netbox#22692](https://github.com/netbox-community/netbox/pull/22692)** (`netbox_targeted`) — `netbox/ipam/migrations/0095_multi_protocol_services.py:87`
   - PR 标题：#20285 - Support multiple protocols per application service via port mappings
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name="servicetemplate",
               name="_ports_lowest",
           )
   ```
3. **[netbox-community/netbox#22692](https://github.com/netbox-community/netbox/pull/22692)** (`netbox_targeted`) — `netbox/ipam/migrations/0095_multi_protocol_services.py:91`
   - PR 标题：#20285 - Support multiple protocols per application service via port mappings
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name="servicetemplate",
               name="ports",
           )
   ```
4. **[netbox-community/netbox#22692](https://github.com/netbox-community/netbox/pull/22692)** (`netbox_targeted`) — `netbox/ipam/migrations/0095_multi_protocol_services.py:95`
   - PR 标题：#20285 - Support multiple protocols per application service via port mappings
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name="servicetemplate",
               name="protocol",
           )
   ```
5. **[netbox-community/netbox#22692](https://github.com/netbox-community/netbox/pull/22692)** (`netbox_targeted`) — `netbox/ipam/migrations/0095_multi_protocol_services.py:99`
   - PR 标题：#20285 - Support multiple protocols per application service via port mappings
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name="service",
               name="_ports_lowest",
           )
   ```
6. **[netbox-community/netbox#22692](https://github.com/netbox-community/netbox/pull/22692)** (`netbox_targeted`) — `netbox/ipam/migrations/0095_multi_protocol_services.py:103`
   - PR 标题：#20285 - Support multiple protocols per application service via port mappings
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name="service",
               name="ports",
           )
   ```
7. **[netbox-community/netbox#22692](https://github.com/netbox-community/netbox/pull/22692)** (`netbox_targeted`) — `netbox/ipam/migrations/0095_multi_protocol_services.py:107`
   - PR 标题：#20285 - Support multiple protocols per application service via port mappings
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name="service",
               name="protocol",
           )
   ```
8. **[DefectDojo/django-DefectDojo#3529](https://github.com/DefectDojo/django-DefectDojo/pull/3529)** (`defectdojo_random`) — `dojo/db_migrations/0069_risk_acceptance.py:41`
   - PR 标题：risk acceptance: enhance!
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='engagement',
               name='risk_path',
           )
   ```
9. **[DefectDojo/django-DefectDojo#3529](https://github.com/DefectDojo/django-DefectDojo/pull/3529)** (`defectdojo_random`) — `dojo/db_migrations/0069_risk_acceptance.py:45`
   - PR 标题：risk acceptance: enhance!
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='risk_acceptance',
               name='compensating_control',
           )
   ```
10. **[DefectDojo/django-DefectDojo#6193](https://github.com/DefectDojo/django-DefectDojo/pull/6193)** (`defectdojo_random`) — `dojo/db_migrations/0172_optimize_usage_of_endpoint_status.py:14`
   - PR 标题：Endpoint_Status: Optimize DB (remove redundancy)
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='endpoint',
               name='endpoint_status',
           )
   ```
11. **[DefectDojo/django-DefectDojo#6193](https://github.com/DefectDojo/django-DefectDojo/pull/6193)** (`defectdojo_random`) — `dojo/db_migrations/0172_optimize_usage_of_endpoint_status.py:18`
   - PR 标题：Endpoint_Status: Optimize DB (remove redundancy)
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='finding',
               name='endpoint_status',
           )
   ```
12. **[DefectDojo/django-DefectDojo#6193](https://github.com/DefectDojo/django-DefectDojo/pull/6193)** (`defectdojo_random`) — `dojo/db_migrations/0172_optimize_usage_of_endpoint_status.py:24`
   - PR 标题：Endpoint_Status: Optimize DB (remove redundancy)
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='finding',
               name='endpoints',
           )
   ```
13. **[DefectDojo/django-DefectDojo#4188](https://github.com/DefectDojo/django-DefectDojo/pull/4188)** (`defectdojo_targeted`) — `dojo/db_migrations/0100_endpoint_userinfo_creation.py:52`
   - PR 标题：Add full support for using ports and userinfo in endpoints
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='endpoint',
               name='fqdn',
           )
   ```
14. **[DefectDojo/django-DefectDojo#4188](https://github.com/DefectDojo/django-DefectDojo/pull/4188)** (`defectdojo_targeted`) — `dojo/db_migrations/0100_endpoint_userinfo_creation.py:56`
   - PR 标题：Add full support for using ports and userinfo in endpoints
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='system_settings',
               name='display_endpoint_uri',
           )
   ```
15. **[inventree/InvenTree#2890](https://github.com/inventree/InvenTree/pull/2890)** (`inventree_random`) — `InvenTree/stock/migrations/0088_remove_stockitem_infinite.py:13`
   - PR 标题：Adds 'consumable' field to BomItem model
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='stockitem',
               name='infinite',
           )
   ```
16. **[inventree/InvenTree#9735](https://github.com/inventree/InvenTree/pull/9735)** (`inventree_random`) — `src/backend/InvenTree/plugin/migrations/0011_delete_notificationusersetting.py:13`
   - PR 标题：[Refactor] Notification plugins
   - 提示：迁移调用 DeleteModel。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.DeleteModel(
               name="NotificationUserSetting",
           )
   ```
17. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/migrations/0037_supplierpart_update_3.py:13`
   - PR 标题：Manufacturer Parts
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='supplierpart',
               name='MPN',
           )
   ```
18. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/migrations/0037_supplierpart_update_3.py:17`
   - PR 标题：Manufacturer Parts
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='supplierpart',
               name='manufacturer',
           )
   ```
19. **[inventree/InvenTree#4732](https://github.com/inventree/InvenTree/pull/4732)** (`inventree_targeted`) — `InvenTree/company/migrations/0065_remove_company_address.py:13`
   - PR 标题：[Feature] Company Addresses
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='company',
               name='address',
           )
   ```

### `data.django_signal_receiver_leak` (`backend_contract` · 17 条 / 6 PR)

1. **[netbox-community/netbox#6011](https://github.com/netbox-community/netbox/pull/6011)** (`netbox_random`) — `netbox/circuits/signals.py:8`
   - PR 标题：Closes #5986: Introduce the cloud model
   - 提示：@receiver(post_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_save, sender=CircuitTermination)
   ```
2. **[netbox-community/netbox#19939](https://github.com/netbox-community/netbox/pull/19939)** (`netbox_random`) — `netbox/core/signals.py:48`
   - PR 标题：Closes #19924: Record model features on ObjectType
   - 提示：@receiver(post_migrate) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_migrate)
   ```
3. **[netbox-community/netbox#10676](https://github.com/netbox-community/netbox/pull/10676)** (`netbox_targeted`) — `netbox/netbox/search/backends.py:235`
   - PR 标题：Closes #10560: New global search
   - 提示：信号 post_save.connect 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   post_save.connect(search_backend.caching_handler)
   ```
4. **[netbox-community/netbox#10676](https://github.com/netbox-community/netbox/pull/10676)** (`netbox_targeted`) — `netbox/netbox/search/backends.py:236`
   - PR 标题：Closes #10560: New global search
   - 提示：信号 post_delete.connect 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   post_delete.connect(search_backend.removal_handler)
   ```
5. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/endpoint/signals.py:13`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(post_delete) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_delete, sender=Endpoint)
   ```
6. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/engagement/signals.py:13`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(post_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_save, sender=Engagement)
   ```
7. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/engagement/signals.py:21`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(pre_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(pre_save, sender=Engagement)
   ```
8. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/engagement/signals.py:38`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(post_delete) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_delete, sender=Engagement)
   ```
9. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/finding_group/signals.py:13`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(post_delete) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_delete, sender=Finding_Group)
   ```
10. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/product/signals.py:13`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(post_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_save, sender=Product)
   ```
11. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/product/signals.py:22`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(post_delete) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_delete, sender=Product)
   ```
12. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/product_type/signals.py:13`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(post_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_save, sender=Product_Type)
   ```
13. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/product_type/signals.py:22`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(post_delete) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_delete, sender=Product_Type)
   ```
14. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/test/signals.py:15`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(post_delete) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_delete, sender=Test)
   ```
15. **[DefectDojo/django-DefectDojo#8824](https://github.com/DefectDojo/django-DefectDojo/pull/8824)** (`defectdojo_random`) — `dojo/test/signals.py:37`
   - PR 标题：Consolidation of notification creation
   - 提示：@receiver(pre_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(pre_save, sender=Test)
   ```
16. **[DefectDojo/django-DefectDojo#9112](https://github.com/DefectDojo/django-DefectDojo/pull/9112)** (`defectdojo_random`) — `dojo/announcement/signals.py:27`
   - PR 标题：API: Add Announcements
   - 提示：@receiver(post_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_save, sender=Announcement)
   ```
17. **[inventree/InvenTree#4732](https://github.com/inventree/InvenTree/pull/4732)** (`inventree_targeted`) — `InvenTree/company/models.py:378`
   - PR 标题：[Feature] Company Addresses
   - 提示：@receiver(pre_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(pre_save, sender=Address)
   ```

### `code.global_mutable_state` (`code_smell` · 14 条 / 11 PR)

1. **[netbox-community/netbox#19900](https://github.com/netbox-community/netbox/pull/19900)** (`netbox_random`) — `netbox/utilities/testing/filtersets.py:36`
   - PR 标题：Closes: #18588: Relabel Service to Application Service
   - 提示：模块或类体把 filter_name_map 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   filter_name_map = {}
   ```
2. **[netbox-community/netbox#10676](https://github.com/netbox-community/netbox/pull/10676)** (`netbox_targeted`) — `netbox/extras/registry.py:32`
   - PR 标题：Closes #10560: New global search
   - 提示：模块或类体把 registry['search'] 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   registry['search'] = dict()
   ```
3. **[DefectDojo/django-DefectDojo#3516](https://github.com/DefectDojo/django-DefectDojo/pull/3516)** (`defectdojo_random`) — `dojo/api_v2/views.py:277`
   - PR 标题：[APIv2] Prefetch Mixins + Composable Swagger Schema
   - 提示：模块或类体把 _related_field_parameters 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   _related_field_parameters = [openapi.Parameter(
                   name="related_fields",
                   in_=openapi.IN_QUERY,
                   description="Expand finding external relations (engagement, environment, product, product_type, test, test_type)",
                   type=openapi.TYPE_BOOLEAN)]
   ```
4. **[DefectDojo/django-DefectDojo#3529](https://github.com/DefectDojo/django-DefectDojo/pull/3529)** (`defectdojo_random`) — `dojo/filters.py:224`
   - PR 标题：risk acceptance: enhance!
   - 提示：模块或类体把 options 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   options = {
           '': (_('Either'), any),
           1: (_('Yes'), accepted),
           2: (_('No'), not_accepted),
           3: (_('Was'), was_accepted),
       }
   ```
5. **[DefectDojo/django-DefectDojo#3566](https://github.com/DefectDojo/django-DefectDojo/pull/3566)** (`defectdojo_random`) — `dojo/templatetags/display_tags.py:66`
   - PR 标题：Add Arbitrary File Uploads
   - 提示：模块或类体把 supported_file_formats 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   supported_file_formats = [
           'apng', 'avif', 'gif', 'jpg',
           'jpeg', 'jfif', 'pjpeg', 'pjp',
           'png', 'svg', 'webp', 'pdf'
   ]
   ```
6. **[DefectDojo/django-DefectDojo#15375](https://github.com/DefectDojo/django-DefectDojo/pull/15375)** (`defectdojo_targeted`) — `dojo/authorization/serializer_guards.py:6`
   - PR 标题：Apply the member-management check on every serializer exposing the field
   - 提示：模块或类体把 _MANAGE_MEMBERS 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   _MANAGE_MEMBERS = {
       "Product": ("Product_Manage_Members", "product"),
       "Product_Type": ("Product_Type_Manage_Members", "product type"),
   }
   ```
7. **[inventree/InvenTree#9735](https://github.com/inventree/InvenTree/pull/9735)** (`inventree_random`) — `src/backend/InvenTree/plugin/registry.py:95`
   - PR 标题：[Refactor] Notification plugins
   - 提示：模块或类体把 MANDATORY_PLUGINS 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   MANDATORY_PLUGINS = [
           'inventreebarcode',
           'bom-exporter',
           'inventree-exporter',
           'inventree-ui-notification',
           'inventree-email-notification',
           'inventreecurrencyexchange',
           'inventreelabel',
           'inventreelabelmachine',
           'parameter-exporter',
       ]
   ```
8. **[inventree/InvenTree#9761](https://github.com/inventree/InvenTree/pull/9761)** (`inventree_random`) — `src/backend/InvenTree/part/api.py:1452`
   - PR 标题：Supplier Mixin
   - 提示：模块或类体把 unique_create_fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   unique_create_fields = ['part', 'template']
   ```
9. **[inventree/InvenTree#1417](https://github.com/inventree/InvenTree/pull/1417)** (`inventree_targeted`) — `InvenTree/company/views.py:444`
   - PR 标题：Manufacturer Parts
   - 提示：模块或类体把 parts 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   parts = []
   ```
10. **[inventree/InvenTree#3414](https://github.com/inventree/InvenTree/pull/3414)** (`inventree_targeted`) — `InvenTree/InvenTree/serializers.py:70`
   - PR 标题：[BUG] Extra url schemes not working.
   - 提示：模块或类体把 serializer_field_mapping 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   serializer_field_mapping = {
           **serializers.ModelSerializer.serializer_field_mapping,
           models.URLField: InvenTreeRestURLField,
       }
   ```
11. **[inventree/InvenTree#6293](https://github.com/inventree/InvenTree/pull/6293)** (`inventree_targeted`) — `src/backend/InvenTree/InvenTree/AllUserRequire2FAMiddleware.py:28`
   - PR 标题：Remove django-allauth-2fa, dj-rest-auth and django-user-sessions    
   - 提示：模块或类体把 allowed_pages 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   allowed_pages = [
           'api-user-meta',
           'api-user-me',
           'api-user-roles',
           'api-inventree-info',
           'api-token',
           # web platform urls
           'password_reset_confirm',
           'platform',
           'platform-wildcard',
           'web-assets',
       ]
   ```
12. **[inventree/InvenTree#6293](https://github.com/inventree/InvenTree/pull/6293)** (`inventree_targeted`) — `src/backend/InvenTree/InvenTree/AllUserRequire2FAMiddleware.py:40`
   - PR 标题：Remove django-allauth-2fa, dj-rest-auth and django-user-sessions    
   - 提示：模块或类体把 app_names 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   app_names = ['headless']
   ```
13. **[inventree/InvenTree#6293](https://github.com/inventree/InvenTree/pull/6293)** (`inventree_targeted`) — `src/backend/InvenTree/InvenTree/management/commands/schema.py:18`
   - PR 标题：Remove django-allauth-2fa, dj-rest-auth and django-user-sessions    
   - 提示：模块或类体把 dja_clean_params 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   dja_clean_params = [
       '#/components/parameters/allauth.SessionToken',
       '#/components/parameters/allauth.Client',
   ]
   ```
14. **[inventree/InvenTree#6293](https://github.com/inventree/InvenTree/pull/6293)** (`inventree_targeted`) — `src/backend/InvenTree/InvenTree/urls.py:123`
   - PR 标题：Remove django-allauth-2fa, dj-rest-auth and django-user-sessions    
   - 提示：模块或类体把 backendpatterns 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   backendpatterns = [
       path(
           'auth/', include('rest_framework.urls', namespace='rest_framework')
       ),  # Used for (DRF) browsable API auth
       path('auth/', auth_request),  # Used for proxies to check if user is authenticated
       path('accounts/', include('allauth.urls')),
       path(
           'accounts/login/',
           RedirectView.as_view(url=f'/{settings.FRONTEND_URL_BASE}', permanent=False),
           name='account_login',
       ),  # Add a redirect for login views
   ... (truncated)
   ```

### `data.django_unique_constraint_added` (`breaking_impact` · 14 条 / 8 PR)

1. **[netbox-community/netbox#6011](https://github.com/netbox-community/netbox/pull/6011)** (`netbox_random`) — `netbox/circuits/migrations/0027_cloud.py:33`
   - PR 标题：Closes #5986: Introduce the cloud model
   - 提示：迁移操作 AddConstraint 对已有表新增 UniqueConstraint，历史重复数据会导致迁移失败并产生表锁风险。
   ```python
   migrations.AddConstraint(
               model_name='cloud',
               constraint=models.UniqueConstraint(fields=('provider', 'name'), name='circuits_cloud_provider_name'),
           )
   ```
2. **[netbox-community/netbox#6011](https://github.com/netbox-community/netbox/pull/6011)** (`netbox_random`) — `netbox/circuits/migrations/0027_cloud.py:37`
   - PR 标题：Closes #5986: Introduce the cloud model
   - 提示：迁移操作 AlterUniqueTogether 对已有表新增复合唯一约束，历史重复数据可能导致迁移失败与锁表。
   ```python
   migrations.AlterUniqueTogether(
               name='cloud',
               unique_together={('provider', 'name')},
           )
   ```
3. **[DefectDojo/django-DefectDojo#14553](https://github.com/DefectDojo/django-DefectDojo/pull/14553)** (`defectdojo_targeted`) — `dojo/db_migrations/0263_language_type_unique_language.py:92`
   - PR 标题：Fix import-languages 500 errors and optimize DB performance
   - 提示：迁移操作 AlterField 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。
   ```python
   migrations.AlterField(
               model_name="language_type",
               name="language",
               field=models.CharField(max_length=100, unique=True),
           )
   ```
4. **[DefectDojo/django-DefectDojo#14553](https://github.com/DefectDojo/django-DefectDojo/pull/14553)** (`defectdojo_targeted`) — `dojo/models.py:4489`
   - PR 标题：Fix import-languages 500 errors and optimize DB performance
   - 提示：模型已有字段 Language_Type.language 新增 unique=True 约束，需确认历史数据无重复并评估锁表影响。
   ```python
   language = models.CharField(max_length=100, null=False, unique=True)
   ```
5. **[inventree/InvenTree#1155](https://github.com/inventree/InvenTree/pull/1155)** (`inventree_random`) — `InvenTree/users/migrations/0005_owner_model.py:23`
   - PR 标题：Stock Locations and Items Ownership
   - 提示：迁移操作 AddConstraint 对已有表新增 UniqueConstraint，历史重复数据会导致迁移失败并产生表锁风险。
   ```python
   migrations.AddConstraint(
               model_name='owner',
               constraint=models.UniqueConstraint(fields=('owner_type', 'owner_id'), name='unique_owner'),
           )
   ```
6. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/migrations/0004_auto_20210111_2302.py:26`
   - PR 标题：Label API
   - 提示：迁移操作 AlterField 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。
   ```python
   migrations.AlterField(
               model_name='stockitemlabel',
               name='label',
               field=models.FileField(help_text='Label template file', unique=True, upload_to=label.models.rename_label, validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['html'])], verbose_name='Label'),
           )
   ```
7. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/migrations/0004_auto_20210111_2302.py:46`
   - PR 标题：Label API
   - 提示：迁移操作 AlterField 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。
   ```python
   migrations.AlterField(
               model_name='stocklocationlabel',
               name='label',
               field=models.FileField(help_text='Label template file', unique=True, upload_to=label.models.rename_label, validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['html'])], verbose_name='Label'),
           )
   ```
8. **[inventree/InvenTree#1243](https://github.com/inventree/InvenTree/pull/1243)** (`inventree_random`) — `InvenTree/report/migrations/0005_auto_20210119_0815.py:25`
   - PR 标题：Improve filter validation for test report
   - 提示：迁移操作 AlterField 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。
   ```python
   migrations.AlterField(
               model_name='testreport',
               name='name',
               field=models.CharField(help_text='Template name', max_length=100, unique=True, verbose_name='Name'),
           )
   ```
9. **[inventree/InvenTree#3267](https://github.com/inventree/InvenTree/pull/3267)** (`inventree_random`) — `InvenTree/order/migrations/0072_alter_salesorder_reference.py:14`
   - PR 标题：Reference fields
   - 提示：迁移操作 AlterField 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。
   ```python
   migrations.AlterField(
               model_name='salesorder',
               name='reference',
               field=models.CharField(default=order.validators.generate_next_sales_order_reference, help_text='Order reference', max_length=64, unique=True, validators=[order.validators.validate_sales_order_reference], verbose_name='Reference'),
           )
   ```
10. **[inventree/InvenTree#3267](https://github.com/inventree/InvenTree/pull/3267)** (`inventree_random`) — `InvenTree/order/migrations/0073_alter_purchaseorder_reference.py:14`
   - PR 标题：Reference fields
   - 提示：迁移操作 AlterField 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。
   ```python
   migrations.AlterField(
               model_name='purchaseorder',
               name='reference',
               field=models.CharField(default=order.validators.generate_next_purchase_order_reference, help_text='Order reference', max_length=64, unique=True, validators=[order.validators.validate_purchase_order_reference], verbose_name='Reference'),
           )
   ```
11. **[inventree/InvenTree#1437](https://github.com/inventree/InvenTree/pull/1437)** (`inventree_targeted`) — `InvenTree/order/migrations/0044_auto_20210404_2016.py:53`
   - PR 标题：Translation improvements
   - 提示：迁移操作 AlterField 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。
   ```python
   migrations.AlterField(
               model_name='purchaseorder',
               name='reference',
               field=models.CharField(help_text='Order reference', max_length=64, unique=True, verbose_name='Reference'),
           )
   ```
12. **[inventree/InvenTree#1437](https://github.com/inventree/InvenTree/pull/1437)** (`inventree_targeted`) — `InvenTree/order/migrations/0044_auto_20210404_2016.py:153`
   - PR 标题：Translation improvements
   - 提示：迁移操作 AlterField 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。
   ```python
   migrations.AlterField(
               model_name='salesorder',
               name='reference',
               field=models.CharField(help_text='Order reference', max_length=64, unique=True, verbose_name='Reference'),
           )
   ```
13. **[inventree/InvenTree#1437](https://github.com/inventree/InvenTree/pull/1437)** (`inventree_targeted`) — `InvenTree/part/migrations/0064_auto_20210404_2016.py:178`
   - PR 标题：Translation improvements
   - 提示：迁移操作 AlterField 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。
   ```python
   migrations.AlterField(
               model_name='partparametertemplate',
               name='name',
               field=models.CharField(help_text='Parameter Name', max_length=100, unique=True, verbose_name='Name'),
           )
   ```
14. **[inventree/InvenTree#4732](https://github.com/inventree/InvenTree/pull/4732)** (`inventree_targeted`) — `InvenTree/company/migrations/0063_auto_20230502_1956.py:33`
   - PR 标题：[Feature] Company Addresses
   - 提示：迁移操作 AddConstraint 对已有表新增 UniqueConstraint，历史重复数据会导致迁移失败并产生表锁风险。
   ```python
   migrations.AddConstraint(
               model_name='address',
               constraint=models.UniqueConstraint(condition=models.Q(('primary', True)), fields=('company',), name='one_primary_per_company'),
           )
   ```

### `code.bare_exception` (`code_smell` · 13 条 / 6 PR)

1. **[DefectDojo/django-DefectDojo#3610](https://github.com/DefectDojo/django-DefectDojo/pull/3610)** (`defectdojo_random`) — `dojo/tools/scantist/parser.py:30`
   - PR 标题：Add Scantist Vulnerability Scan Parser
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
               content = json.loads(result_data)
   ```
2. **[DefectDojo/django-DefectDojo#12700](https://github.com/DefectDojo/django-DefectDojo/pull/12700)** (`defectdojo_random`) — `dojo/management/commands/import_all_unittest_scans.py:185`
   - PR 标题：add management command to import all unit test sample scans
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
                       logger.exception(f"failed to load {module_name}")
                       raise
   ```
3. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/api.py:180`
   - PR 标题：Label API
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
   
               e = sys.exc_info()[1]
               
               data = {
                   'error': _('Error during label rendering'),
                   'message': str(e),
               }
   
               return Response(data, status=400)
   ```
4. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/api.py:333`
   - PR 标题：Label API
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
               e = sys.exc_info()[1]
   
               data = {
                   'error': _('Error during label rendering'),
                   'message': str(e),
               }
   
               return Response(data, status=400)
   ```
5. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/apps.py:31`
   - PR 标题：Label API
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
               # Database might not by ready yet
               return
   ```
6. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/apps.py:91`
   - PR 标题：Label API
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
                   pass
   ```
7. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/apps.py:102`
   - PR 标题：Label API
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
               # Database might not yet be ready
               return
   ```
8. **[inventree/InvenTree#1212](https://github.com/inventree/InvenTree/pull/1212)** (`inventree_random`) — `InvenTree/label/apps.py:167`
   - PR 标题：Label API
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
                   pass
   ```
9. **[inventree/InvenTree#1270](https://github.com/inventree/InvenTree/pull/1270)** (`inventree_random`) — `InvenTree/report/apps.py:30`
   - PR 标题：Adds "report snippet" class allowing re-usable report snippets
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
               # Database is not ready yet
               return
   ```
10. **[inventree/InvenTree#1270](https://github.com/inventree/InvenTree/pull/1270)** (`inventree_random`) — `InvenTree/report/apps.py:91`
   - PR 标题：Adds "report snippet" class allowing re-usable report snippets
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
                   pass
   ```
11. **[inventree/InvenTree#1292](https://github.com/inventree/InvenTree/pull/1292)** (`inventree_random`) — `InvenTree/report/apps.py:90`
   - PR 标题：BOM report
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
               # Database is not ready yet
               return
   ```
12. **[inventree/InvenTree#1292](https://github.com/inventree/InvenTree/pull/1292)** (`inventree_random`) — `InvenTree/report/apps.py:113`
   - PR 标题：BOM report
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
               # Database is not ready yet
               return
   ```
13. **[inventree/InvenTree#6772](https://github.com/inventree/InvenTree/pull/6772)** (`inventree_targeted`) — `src/backend/InvenTree/machine/registry.py:275`
   - PR 标题：Fix machine request pickeling and settings
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
                   # machine does not exist anymore, hash will be different
                   pass
   ```

### `api.drf_serializer_fields_all_exposed` (`backend_contract` · 7 条 / 5 PR)

1. **[DefectDojo/django-DefectDojo#3562](https://github.com/DefectDojo/django-DefectDojo/pull/3562)** (`defectdojo_random`) — `dojo/api_v2/serializers.py:1540`
   - PR 标题：system settings through apiv2
   - 提示：序列化器 SystemSettingsSerializer 的 Meta.fields 使用 '__all__' 全字段暴露。后续模型新增敏感字段将自动暴露，建议改为显式字段白名单。
   ```python
   fields = '__all__'
   ```
2. **[DefectDojo/django-DefectDojo#3566](https://github.com/DefectDojo/django-DefectDojo/pull/3566)** (`defectdojo_random`) — `dojo/api_v2/serializers.py:363`
   - PR 标题：Add Arbitrary File Uploads
   - 提示：序列化器 FileSerializer 的 Meta.fields 使用 '__all__' 全字段暴露。后续模型新增敏感字段将自动暴露，建议改为显式字段白名单。
   ```python
   fields = '__all__'
   ```
3. **[DefectDojo/django-DefectDojo#3566](https://github.com/DefectDojo/django-DefectDojo/pull/3566)** (`defectdojo_random`) — `dojo/api_v2/serializers.py:1540`
   - PR 标题：Add Arbitrary File Uploads
   - 提示：序列化器 AddNewFileOptionSerializer 的 Meta.fields 使用 '__all__' 全字段暴露。后续模型新增敏感字段将自动暴露，建议改为显式字段白名单。
   ```python
   fields = '__all__'
   ```
4. **[DefectDojo/django-DefectDojo#7311](https://github.com/DefectDojo/django-DefectDojo/pull/7311)** (`defectdojo_random`) — `dojo/api_v2/serializers.py:3181`
   - PR 标题：Notifications: Add support for webhooks
   - 提示：序列化器 NotificationWebhooksSerializer 的 Meta.fields 使用 '__all__' 全字段暴露。后续模型新增敏感字段将自动暴露，建议改为显式字段白名单。
   ```python
   fields = "__all__"
   ```
5. **[DefectDojo/django-DefectDojo#9112](https://github.com/DefectDojo/django-DefectDojo/pull/9112)** (`defectdojo_random`) — `dojo/api_v2/serializers.py:3157`
   - PR 标题：API: Add Announcements
   - 提示：序列化器 AnnouncementSerializer 的 Meta.fields 使用 '__all__' 全字段暴露。后续模型新增敏感字段将自动暴露，建议改为显式字段白名单。
   ```python
   fields = "__all__"
   ```
6. **[DefectDojo/django-DefectDojo#4965](https://github.com/DefectDojo/django-DefectDojo/pull/4965)** (`defectdojo_targeted`) — `dojo/api_v2/serializers.py:1556`
   - PR 标题：Implementation for Engagement_Presets and Network_Locations API
   - 提示：序列化器 EngagementPresetsSerializer 的 Meta.fields 使用 '__all__' 全字段暴露。后续模型新增敏感字段将自动暴露，建议改为显式字段白名单。
   ```python
   fields = '__all__'
   ```
7. **[DefectDojo/django-DefectDojo#4965](https://github.com/DefectDojo/django-DefectDojo/pull/4965)** (`defectdojo_targeted`) — `dojo/api_v2/serializers.py:1562`
   - PR 标题：Implementation for Engagement_Presets and Network_Locations API
   - 提示：序列化器 NetworkLocationsSerializer 的 Meta.fields 使用 '__all__' 全字段暴露。后续模型新增敏感字段将自动暴露，建议改为显式字段白名单。
   ```python
   fields = '__all__'
   ```

### `api.drf_viewset_action_changed` (`backend_contract` · 6 条 / 3 PR)

1. **[netbox-community/netbox#5924](https://github.com/netbox-community/netbox/pull/5924)** (`netbox_random`) — `netbox/netbox/api/views.py:256`
   - PR 标题：Fixes #5913: Improve change logging
   - 提示：ViewSet ModelViewSet 标准动作 destroy added。此线索只表示本文件动作集合变化，不表示 URL 已变。
   ```python
   def destroy(self, request, *args, **kwargs):
           # Hotwire get_object() to ensure we save a pre-change snapshot
           self.get_object = self.get_object_with_snapshot
           return super().destroy(request, *args, **kwargs)
   ```
2. **[netbox-community/netbox#5924](https://github.com/netbox-community/netbox/pull/5924)** (`netbox_random`) — `netbox/netbox/api/views.py:238`
   - PR 标题：Fixes #5913: Improve change logging
   - 提示：ViewSet ModelViewSet 标准动作 update added。此线索只表示本文件动作集合变化，不表示 URL 已变。
   ```python
   def update(self, request, *args, **kwargs):
           # Hotwire get_object() to ensure we save a pre-change snapshot
           self.get_object = self.get_object_with_snapshot
           return super().update(request, *args, **kwargs)
   ```
3. **[netbox-community/netbox#22452](https://github.com/netbox-community/netbox/pull/22452)** (`netbox_targeted`) — `netbox/netbox/api/viewsets/__init__.py:248`
   - PR 标题：Closes #21992: Enable background job support for REST API bulk requests
   - 提示：ViewSet NetBoxModelViewSet 标准动作 create added。此线索只表示本文件动作集合变化，不表示 URL 已变。
   ```python
   def create(self, request, *args, **kwargs):
           # If background processing was requested for a bulk (list) create, validate and enqueue.
           # Single-object creates always run synchronously.
           if (response := self._maybe_background_bulk_create(request)) is not None:
               return response
   
           serializer = self.get_serializer(data=request.data)
           serializer.is_valid(raise_exception=True)
           bulk_create = getattr(serializer, 'many', False)
   ... (truncated)
   ```
4. **[DefectDojo/django-DefectDojo#3566](https://github.com/DefectDojo/django-DefectDojo/pull/3566)** (`defectdojo_random`) — `dojo/api_v2/views.py:221`
   - PR 标题：Add Arbitrary File Uploads
   - 提示：ViewSet EngagementViewSet 新增 @action 方法 files。此线索只表示本文件动作集合变化，不表示 URL 已变。
   ```python
   def files(self, request, pk=None):
           engagement = get_object_or_404(Engagement.objects, id=pk)
           if request.method == 'POST':
               new_file = serializers.FileSerializer(data=request.data)
               if new_file.is_valid():
                   title = new_file.validated_data['title']
                   file = new_file.validated_data['file']
               else:
                   return Response(new_file.errors,
                       status=status.HTTP_400_BAD_REQUEST)
   ... (truncated)
   ```
5. **[DefectDojo/django-DefectDojo#3566](https://github.com/DefectDojo/django-DefectDojo/pull/3566)** (`defectdojo_random`) — `dojo/api_v2/views.py:502`
   - PR 标题：Add Arbitrary File Uploads
   - 提示：ViewSet FindingViewSet 新增 @action 方法 files。此线索只表示本文件动作集合变化，不表示 URL 已变。
   ```python
   def files(self, request, pk=None):
           finding = get_object_or_404(Finding.objects, id=pk)
           if request.method == 'POST':
               new_file = serializers.FileSerializer(data=request.data)
               if new_file.is_valid():
                   title = new_file.validated_data['title']
                   file = new_file.validated_data['file']
               else:
                   return Response(new_file.errors,
                       status=status.HTTP_400_BAD_REQUEST)
   ... (truncated)
   ```
6. **[DefectDojo/django-DefectDojo#3566](https://github.com/DefectDojo/django-DefectDojo/pull/3566)** (`defectdojo_random`) — `dojo/api_v2/views.py:1146`
   - PR 标题：Add Arbitrary File Uploads
   - 提示：ViewSet TestsViewSet 新增 @action 方法 files。此线索只表示本文件动作集合变化，不表示 URL 已变。
   ```python
   def files(self, request, pk=None):
           test = get_object_or_404(Test.objects, id=pk)
           if request.method == 'POST':
               new_file = serializers.FileSerializer(data=request.data)
               if new_file.is_valid():
                   title = new_file.validated_data['title']
                   file = new_file.validated_data['file']
               else:
                   return Response(new_file.errors,
                       status=status.HTTP_400_BAD_REQUEST)
   
               f
   ... (truncated)
   ```

### `api.django_url_pattern_changed` (`backend_contract` · 5 条 / 4 PR)

1. **[netbox-community/netbox#6062](https://github.com/netbox-community/netbox/pull/6062)** (`netbox_random`) — `netbox/ipam/urls.py:102`
   - PR 标题：Closes #5971: Dedicated views for organizational models
   - 提示：删除路由声明 'vlan-groups/<int:pk>/vlans/'。此线索不表示线上路由已 404。
   ```python
   path('vlan-groups/<int:pk>/vlans/', views.VLANGroupVLANsView.as_view(), name='vlangroup_vlans')
   ```
2. **[inventree/InvenTree#9914](https://github.com/inventree/InvenTree/pull/9914)** (`inventree_random`) — `src/backend/InvenTree/InvenTree/urls.py:186`
   - PR 标题：Fix for URL redirect
   - 提示：路由声明 '^.*$' 视图变更 ('RedirectView.as_view(url=settings.FRONTEND_URL_BASE, permanent=False)' → 'RedirectView.as_view(url=f'/{settings.FRONTEND_URL_BASE}', permanent=False)')。此线索不表示线上路由已 404。
   ```python
   re_path(
           r'^.*$',
           RedirectView.as_view(url=f'/{settings.FRONTEND_URL_BASE}', permanent=False),
           name='index',
       )
   ```
3. **[inventree/InvenTree#3143](https://github.com/inventree/InvenTree/pull/3143)** (`inventree_targeted`) — `InvenTree/InvenTree/urls.py:77`
   - PR 标题：Refactor stock item test result form for API
   - 提示：删除路由声明 '^category/'。此线索不表示线上路由已 404。
   ```python
   re_path(r'^category/', SettingCategorySelectView.as_view(), name='settings-category')
   ```
4. **[inventree/InvenTree#3143](https://github.com/inventree/InvenTree/pull/3143)** (`inventree_targeted`) — `InvenTree/stock/urls.py:23`
   - PR 标题：Refactor stock item test result form for API
   - 提示：删除路由声明 '^delete_test_data/'。此线索不表示线上路由已 404。
   ```python
   re_path(r'^delete_test_data/', views.StockItemDeleteTestData.as_view(), name='stock-item-delete-test-data')
   ```
5. **[inventree/InvenTree#6293](https://github.com/inventree/InvenTree/pull/6293)** (`inventree_targeted`) — `src/backend/InvenTree/users/api.py:300`
   - PR 标题：Remove django-allauth-2fa, dj-rest-auth and django-user-sessions    
   - 提示：路由声明 'token/' 视图变更 ('GetAuthToken.as_view()' → 'ensure_csrf_cookie(GetAuthToken.as_view())')。此线索不表示线上路由已 404。
   ```python
   path('token/', ensure_csrf_cookie(GetAuthToken.as_view()), name='api-token')
   ```

### `code.mutable_default_argument` (`code_smell` · 4 条 / 3 PR)

1. **[DefectDojo/django-DefectDojo#9112](https://github.com/DefectDojo/django-DefectDojo/pull/9112)** (`defectdojo_random`) — `unittests/test_swagger_schema.py:831`
   - PR 标题：API: Add Announcements
   - 提示：函数 AnnouncementTest.test_post_endpoint 参数 extra_data 使用可变对象 (list_display) 作为默认值。此线索不表示已发生串扰。
   ```python
   def test_post_endpoint(self, extra_data=[], extra_args=None):
           self.skipTest('Only one Announcement can exists')
   ```
2. **[inventree/InvenTree#1232](https://github.com/inventree/InvenTree/pull/1232)** (`inventree_random`) — `InvenTree/order/test_api.py:35`
   - PR 标题：Purchase order target date
   - 提示：函数 OrderTest.doGet 参数 data 使用可变对象 (dict_display) 作为默认值。此线索不表示已发生串扰。
   ```python
   def doGet(self, url, data={}):
   
           return self.client.get(url, data=data, format='json')
   ```
3. **[inventree/InvenTree#1232](https://github.com/inventree/InvenTree/pull/1232)** (`inventree_random`) — `InvenTree/order/test_api.py:39`
   - PR 标题：Purchase order target date
   - 提示：函数 OrderTest.doPost 参数 data 使用可变对象 (dict_display) 作为默认值。此线索不表示已发生串扰。
   ```python
   def doPost(self, url, data={}):
           return self.client.post(url, data=data, format='json')
   ```
4. **[inventree/InvenTree#1242](https://github.com/inventree/InvenTree/pull/1242)** (`inventree_random`) — `InvenTree/label/test_api.py:36`
   - PR 标题：Batch reports
   - 提示：函数 TestReportTests.do_list 参数 filters 使用可变对象 (dict_display) 作为默认值。此线索不表示已发生串扰。
   ```python
   def do_list(self, filters={}):
   
           response = self.client.get(self.list_url, filters, format='json')
   
           self.assertEqual(response.status_code, 200)
   
           return response.data
   ```

### `auth.drf_permission_decorator_removed` (`backend_contract` · 3 条 / 1 PR)

1. **[DefectDojo/django-DefectDojo#3757](https://github.com/DefectDojo/django-DefectDojo/pull/3757)** (`defectdojo_targeted`) — `dojo/product/views.py:697`
   - PR 标题：AuthZv2.0: Object-based authorization (1st pull request)
   - 提示：所有者 new_product 移除装饰器 user_passes_test(lambda u: u.is_staff)。此线索只表示声明消失，不表示请求已越权。
   ```python
   user_passes_test(lambda u: u.is_staff)
   ```
2. **[DefectDojo/django-DefectDojo#3757](https://github.com/DefectDojo/django-DefectDojo/pull/3757)** (`defectdojo_targeted`) — `dojo/product_type/views.py:106`
   - PR 标题：AuthZv2.0: Object-based authorization (1st pull request)
   - 提示：所有者 delete_product_type 移除装饰器 user_passes_test(lambda u: u.is_staff)。此线索只表示声明消失，不表示请求已越权。
   ```python
   user_passes_test(lambda u: u.is_staff)
   ```
3. **[DefectDojo/django-DefectDojo#3757](https://github.com/DefectDojo/django-DefectDojo/pull/3757)** (`defectdojo_targeted`) — `dojo/product_type/views.py:139`
   - PR 标题：AuthZv2.0: Object-based authorization (1st pull request)
   - 提示：所有者 edit_product_type 移除装饰器 user_passes_test(lambda u: u.is_staff)。此线索只表示声明消失，不表示请求已越权。
   ```python
   user_passes_test(lambda u: u.is_staff)
   ```

### `data.django_irreversible_migration` (`breaking_impact` · 3 条 / 2 PR)

1. **[netbox-community/netbox#22692](https://github.com/netbox-community/netbox/pull/22692)** (`netbox_targeted`) — `netbox/ipam/migrations/0095_multi_protocol_services.py:72`
   - PR 标题：#20285 - Support multiple protocols per application service via port mappings
   - 提示：数据迁移 RunPython 缺少有效的反向参数 reverse_code（缺失或为 None），回滚时将触发 IrreversibleError。
   ```python
   migrations.RunPython(populate_port_mappings)
   ```
2. **[DefectDojo/django-DefectDojo#4188](https://github.com/DefectDojo/django-DefectDojo/pull/4188)** (`defectdojo_targeted`) — `dojo/db_migrations/0100_endpoint_userinfo_creation.py:51`
   - PR 标题：Add full support for using ports and userinfo in endpoints
   - 提示：数据迁移 RunPython 缺少有效的反向参数 reverse_code（缺失或为 None），回滚时将触发 IrreversibleError。
   ```python
   migrations.RunPython(move_fqdn_to_host)
   ```
3. **[DefectDojo/django-DefectDojo#4188](https://github.com/DefectDojo/django-DefectDojo/pull/4188)** (`defectdojo_targeted`) — `dojo/db_migrations/0101_endpoint_host_migration.py:18`
   - PR 标题：Add full support for using ports and userinfo in endpoints
   - 提示：数据迁移 RunPython 缺少有效的反向参数 reverse_code（缺失或为 None），回滚时将触发 IrreversibleError。
   ```python
   migrations.RunPython(clean_hosts)
   ```

### `data.django_non_null_constraint_tightened` (`breaking_impact` · 3 条 / 3 PR)

1. **[netbox-community/netbox#19908](https://github.com/netbox-community/netbox/pull/19908)** (`netbox_random`) — `netbox/core/migrations/0017_objectchange_message.py:11`
   - PR 标题：Closes #19713: Enable recording user messages in the change log
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='objectchange',
               name='message',
               field=models.CharField(blank=True, editable=False, max_length=200),
           )
   ```
2. **[netbox-community/netbox#18911](https://github.com/netbox-community/netbox/pull/18911)** (`netbox_targeted`) — `netbox/extras/migrations/0125_exporttemplate_file_name.py:11`
   - PR 标题：Fixes #17443: Adds ExportTemplate.file_name field
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='exporttemplate',
               name='file_name',
               field=models.CharField(blank=True, max_length=200),
           )
   ```
3. **[inventree/InvenTree#6149](https://github.com/inventree/InvenTree/pull/6149)** (`inventree_random`) — `InvenTree/stock/migrations/0109_add_additional_test_fields.py:24`
   - PR 标题：Add additional test fields
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='stockitemtestresult',
               name='test_station',
               field=models.CharField(blank=True, help_text='The identifier of the test station where the test was performed', max_length=500, verbose_name='Test station'),
           )
   ```

### `api.drf_public_parameter_removed` (`backend_contract` · 2 条 / 2 PR)

1. **[netbox-community/netbox#5924](https://github.com/netbox-community/netbox/pull/5924)** (`netbox_random`) — `netbox/extras/api/serializers.py:341`
   - PR 标题：Fixes #5913: Improve change logging
   - 提示：序列化器 ObjectChangeSerializer 的 Meta.fields 去掉 object_data。此线索不表示客户端已失败。
   ```python
   fields = [
               'id', 'url', 'time', 'user', 'user_name', 'request_id', 'action', 'changed_object_type',
               'changed_object_id', 'changed_object', 'prechange_data', 'postchange_data',
           ]
   ```
2. **[DefectDojo/django-DefectDojo#3757](https://github.com/DefectDojo/django-DefectDojo/pull/3757)** (`defectdojo_targeted`) — `dojo/api_v2/serializers.py:417`
   - PR 标题：AuthZv2.0: Object-based authorization (1st pull request)
   - 提示：序列化器 ProductTypeSerializer 的 Meta.exclude 去掉 authorized_users。此线索不表示客户端已失败。
   ```python
   exclude = ['authorized_users']
   ```

### `code.http_request_without_timeout` (`code_smell` · 2 条 / 2 PR)

1. **[netbox-community/netbox#19815](https://github.com/netbox-community/netbox/pull/19815)** (`netbox_random`) — `netbox/core/jobs.py:166`
   - PR 标题：Closes #18349: Replace houskeeping management command with a system job
   - 提示：外部 HTTP 调用 requests.get 未指定 timeout 参数，上游无响应时可能耗尽后端 Worker 线程/连接池。
   ```python
   requests.get(
                   url=settings.RELEASE_CHECK_URL,
                   headers={'Accept': 'application/vnd.github.v3+json'},
                   proxies=resolve_proxies(url=settings.RELEASE_CHECK_URL)
               )
   ```
2. **[inventree/InvenTree#9735](https://github.com/inventree/InvenTree/pull/9735)** (`inventree_random`) — `src/backend/InvenTree/plugin/builtin/integration/core_notifications.py:141`
   - PR 标题：[Refactor] Notification plugins
   - 提示：外部 HTTP 调用 requests.post 未指定 timeout 参数，上游无响应时可能耗尽后端 Worker 线程/连接池。
   ```python
   requests.post(
               url,
               json={
                   'text': str(context['message']),
                   'blocks': [
                       {
                           'type': 'section',
                           'text': {'type': 'plain_text', 'text': str(context['name'])},
                       },
                       {
                           'type': 'section',
                           'text': {'type': 'mrkdwn', 'text': str(context['message'])},
                           'acc
   ... (truncated)
   ```

### `data.django_field_rename_without_db_column` (`breaking_impact` · 2 条 / 2 PR)

1. **[DefectDojo/django-DefectDojo#6193](https://github.com/DefectDojo/django-DefectDojo/pull/6193)** (`defectdojo_random`) — `dojo/models.py:1413`
   - PR 标题：Endpoint_Status: Optimize DB (remove redundancy)
   - 提示：模型 Endpoint 字段 endpoint_status → findings 且未见 db_column。此线索不表示列数据已丢失。
   ```python
   findings = models.ManyToManyField("Finding",
                                         blank=True,
                                         verbose_name=_('Findings'),
                                         through=Endpoint_Status)
   ```
2. **[DefectDojo/django-DefectDojo#4188](https://github.com/DefectDojo/django-DefectDojo/pull/4188)** (`defectdojo_targeted`) — `dojo/models.py:1063`
   - PR 标题：Add full support for using ports and userinfo in endpoints
   - 提示：模型 Endpoint 字段 fqdn → userinfo 且未见 db_column。此线索不表示列数据已丢失。
   ```python
   userinfo = models.CharField(null=True, blank=True, max_length=500,
                                 help_text="User info as 'alice', 'bob', etc.")
   ```

### `data.django_raw_sql_execution` (`backend_contract` · 2 条 / 2 PR)

1. **[netbox-community/netbox#10676](https://github.com/netbox-community/netbox/pull/10676)** (`netbox_targeted`) — `netbox/netbox/search/backends.py:129`
   - PR 标题：Closes #10560: New global search
   - 提示：调用 CachedValue.objects.prefetch_related(*prefetch).raw。此线索只标记原生 SQL 调用形态，供人工复核，不表示已经存在注入，也不表示这条语句不该出现。证据保留完整调用名和路径，不截取 SQL 字符串来判断它是否安全。
   ```python
   CachedValue.objects.prefetch_related(*prefetch).raw(
               f"SELECT * FROM ({sql}) t WHERE row_number = 1",
               params
           )
   ```
2. **[netbox-community/netbox#22692](https://github.com/netbox-community/netbox/pull/22692)** (`netbox_targeted`) — `netbox/ipam/migrations/0095_multi_protocol_services.py:46`
   - PR 标题：#20285 - Support multiple protocols per application service via port mappings
   - 提示：调用 cursor.execute。此线索只标记原生 SQL 调用形态，供人工复核，不表示已经存在注入，也不表示这条语句不该出现。证据保留完整调用名和路径，不截取 SQL 字符串来判断它是否安全。
   ```python
   cursor.execute(POPULATE_PORT_MAPPINGS_SQL.format(table=table))
   ```

### `api.drf_public_parameter_added` (`backend_contract` · 1 条 / 1 PR)

1. **[inventree/InvenTree#3267](https://github.com/inventree/InvenTree/pull/3267)** (`inventree_random`) — `InvenTree/build/serializers.py:77`
   - PR 标题：Reference fields
   - 提示：序列化器 BuildSerializer 新增必填字段 reference。此线索不表示客户端已失败。
   ```python
   reference = serializers.CharField(required=True)
   ```

### `auth.django_csrf_exempt_added` (`backend_contract` · 1 条 / 1 PR)

1. **[DefectDojo/django-DefectDojo#3608](https://github.com/DefectDojo/django-DefectDojo/pull/3608)** (`defectdojo_random`) — `dojo/api.py:103`
   - PR 标题：APIv1: disable by default
   - 提示：所有者 BaseModelResource.wrap_view.wrapper 新增装饰器 csrf_exempt。此线索只要求复核 CSRF 中间件覆盖，不表示跨站请求已发生。
   ```python
   csrf_exempt
   ```
