# Prisk v1.4 真实 PR 命中 (`Hit`) 代码切片透明审阅清单

> 本文件直接汇总真实隔离开源 PR 批跑中 **24 条研究规则** 触发的 `Hit` 告警与代码切片，用于直观核查哪些告警是高价值复核信号、哪些属于机械误报或高频噪音，并作为 Task 035 治噪调权与论文案例展示的透明依据。

- 统计口径：`research_only = True`
- 触发规则数：`16` 条
- 真实 `Hit` 总条目数：`988` 条

## 1. 触发规则分布速览

| Rule ID | 阵营 | 命中条目数 | 涉及 PR 数 | 队列分布 |
| :--- | :--- | :---: | :---: | :--- |
| `code.global_mutable_state` | `code_smell` | 561 | 59 | `defectdojo_drf`: 31, `netbox_random`: 204, `netbox_targeted`: 182, `saleor_non_drf`: 144 |
| `api.django_url_pattern_changed` | `backend_contract` | 174 | 17 | `defectdojo_drf`: 1, `netbox_random`: 117, `netbox_targeted`: 56 |
| `data.django_destructive_migration` | `breaking_impact` | 73 | 8 | `netbox_random`: 30, `netbox_targeted`: 43 |
| `data.django_non_null_constraint_tightened` | `breaking_impact` | 59 | 5 | `netbox_random`: 10, `netbox_targeted`: 49 |
| `workflow.test_collaboration_gap` | `breaking_impact` | 45 | 45 | `defectdojo_drf`: 4, `netbox_random`: 35, `netbox_targeted`: 5, `saleor_non_drf`: 1 |
| `code.deep_control_flow` | `code_smell` | 31 | 10 | `defectdojo_drf`: 10, `netbox_random`: 11, `netbox_targeted`: 9, `saleor_non_drf`: 1 |
| `api.drf_public_parameter_removed` | `backend_contract` | 10 | 3 | `defectdojo_drf`: 2, `netbox_random`: 8 |
| `code.assert_in_production` | `code_smell` | 9 | 1 | `netbox_random`: 9 |
| `code.swallowed_exception` | `code_smell` | 6 | 6 | `defectdojo_drf`: 1, `netbox_random`: 3, `netbox_targeted`: 1, `saleor_non_drf`: 1 |
| `data.django_signal_receiver_leak` | `backend_contract` | 6 | 6 | `netbox_random`: 3, `netbox_targeted`: 3 |
| `api.drf_viewset_action_changed` | `backend_contract` | 3 | 3 | `defectdojo_drf`: 2, `netbox_targeted`: 1 |
| `code.hardcoded_secret` | `code_smell` | 3 | 2 | `saleor_non_drf`: 3 |
| `code.mutable_default_argument` | `code_smell` | 3 | 3 | `netbox_random`: 2, `saleor_non_drf`: 1 |
| `data.django_raw_sql_execution` | `backend_contract` | 3 | 3 | `netbox_random`: 1, `netbox_targeted`: 2 |
| `code.bare_exception` | `code_smell` | 1 | 1 | `defectdojo_drf`: 1 |
| `code.unmanaged_open` | `code_smell` | 1 | 1 | `defectdojo_drf`: 1 |

## 2. 逐规则真实命中切片明细

### `code.global_mutable_state` (`code_smell` · 561 条 / 59 PR)

1. **[netbox-community/netbox#3836](https://github.com/netbox-community/netbox/pull/3836)** (`netbox_random`) — `netbox/dcim/forms.py:650`
   - PR 标题：Add region and region_id filters where missing
   - 提示：模块或类体把 field_order 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   field_order = ['q', 'region', 'site', 'group_id', 'status', 'role', 'tenant_group', 'tenant']
   ```
2. **[netbox-community/netbox#3836](https://github.com/netbox-community/netbox/pull/3836)** (`netbox_random`) — `netbox/ipam/forms.py:495`
   - PR 标题：Add region and region_id filters where missing
   - 提示：模块或类体把 field_order 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   field_order = [
           'q', 'within_include', 'family', 'mask_length', 'vrf_id', 'status', 'region', 'site', 'role', 'tenant_group',
           'tenant', 'is_pool', 'expand',
       ]
   ```
3. **[netbox-community/netbox#3836](https://github.com/netbox-community/netbox/pull/3836)** (`netbox_random`) — `netbox/ipam/forms.py:1242`
   - PR 标题：Add region and region_id filters where missing
   - 提示：模块或类体把 field_order 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   field_order = ['q', 'region', 'site', 'group_id', 'status', 'role', 'tenant_group', 'tenant']
   ```
4. **[netbox-community/netbox#3845](https://github.com/netbox-community/netbox/pull/3845)** (`netbox_random`) — `netbox/dcim/forms.py:711`
   - PR 标题：Fixes #3187: Elevation rack filter
   - 提示：模块或类体把 field_order 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   field_order = ['q', 'region', 'site', 'group_id', 'id', 'status', 'role', 'tenant_group', 'tenant']
   ```
5. **[netbox-community/netbox#3879](https://github.com/netbox-community/netbox/pull/3879)** (`netbox_random`) — `netbox/dcim/fields.py:12`
   - PR 标题：Fixes #3876: Min/max values for ASN field
   - 提示：模块或类体把 default_validators 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   default_validators = [
           MinValueValidator(BGP_ASN_MIN),
           MaxValueValidator(BGP_ASN_MAX),
       ]
   ```
6. **[netbox-community/netbox#3889](https://github.com/netbox-community/netbox/pull/3889)** (`netbox_random`) — `netbox/extras/admin.py:134`
   - PR 标题：Fixes #3520: Add template_language to extras.Graph
   - 提示：模块或类体把 list_display 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   list_display = [
           'name', 'type', 'weight', 'template_language', 'source',
       ]
   ```
7. **[netbox-community/netbox#3889](https://github.com/netbox-community/netbox/pull/3889)** (`netbox_random`) — `netbox/extras/admin.py:137`
   - PR 标题：Fixes #3520: Add template_language to extras.Graph
   - 提示：模块或类体把 list_filter 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   list_filter = [
           'type', 'template_language',
       ]
   ```
8. **[netbox-community/netbox#3889](https://github.com/netbox-community/netbox/pull/3889)** (`netbox_random`) — `netbox/extras/api/serializers.py:37`
   - PR 标题：Fixes #3520: Add template_language to extras.Graph
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = ['id', 'type', 'weight', 'name', 'template_language', 'source', 'link']
   ```
9. **[netbox-community/netbox#3889](https://github.com/netbox-community/netbox/pull/3889)** (`netbox_random`) — `netbox/extras/filters.py:95`
   - PR 标题：Fixes #3520: Add template_language to extras.Graph
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = ['type', 'name', 'template_language']
   ```
10. **[netbox-community/netbox#3889](https://github.com/netbox-community/netbox/pull/3889)** (`netbox_random`) — `netbox/extras/migrations/0033_graph_type_template_language.py:46`
   - PR 标题：Fixes #3520: Add template_language to extras.Graph
   - 提示：模块或类体把 operations 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   operations = [
           # We have to swap the legacy IDs to ContentType PKs *before* we alter the field, to avoid triggering an
           # IntegrityError on the ForeignKey.
           migrations.RunPython(
               code=graph_type_to_fk
           ),
           migrations.AlterField(
               model_name='graph',
               name='type',
               field=models.ForeignKey(
                   limit_choices_to={'model__in': ['device', 'interface', 'provider', 'site']},
   ... (truncated)
   ```
11. **[netbox-community/netbox#3889](https://github.com/netbox-community/netbox/pull/3889)** (`netbox_random`) — `netbox/extras/migrations/0034_configcontext_tags.py:9`
   - PR 标题：Fixes #3520: Add template_language to extras.Graph
   - 提示：模块或类体把 dependencies 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   dependencies = [
           ('extras', '0033_graph_type_template_language'),
       ]
   ```
12. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/api/serializers.py:111`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'circuit', 'term_side', 'site', 'provider_network', 'port_speed', 'upstream_speed',
               'xconnect_id', 'pp_info', 'description', 'mark_connected', 'cable', 'cable_end', 'link_peers',
               'link_peers_type', 'tags', 'custom_fields', 'created', 'last_updated', '_occupied',
           ]
   ```
13. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/filtersets.py:227`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = ['id', 'term_side', 'port_speed', 'upstream_speed', 'xconnect_id', 'description', 'cable_end']
   ```
14. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/migrations/0036_circuit_termination_date_tags_custom_fields.py:9`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 dependencies 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   dependencies = [
           ('circuits', '0035_provider_asns'),
       ]
   ```
15. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/migrations/0036_circuit_termination_date_tags_custom_fields.py:13`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 operations 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   operations = [
   
           # Create CableTermination model
           migrations.CreateModel(
               name='CableTermination',
               fields=[
                   ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                   ('cable_end', models.CharField(max_length=1)),
                   ('termination_id', models.PositiveBigIntegerField()),
                   ('cable', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name=
   ... (truncated)
   ```
16. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/migrations/0037_new_cabling_models.py:6`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 dependencies 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   dependencies = [
           ('dcim', '0160_populate_cable_ends'),
       ]
   ```
17. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/migrations/0037_new_cabling_models.py:10`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 operations 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   operations = [
   
           # Remove old fields from Cable
           migrations.AlterModelOptions(
               name='cable',
               options={'ordering': ('pk',)},
           ),
           migrations.AlterUniqueTogether(
               name='cable',
               unique_together=set(),
           ),
           migrations.RemoveField(
               model_name='cable',
               name='termination_a_id',
           ),
           migrations.RemoveField(
               model_name='cable',
               name='t
   ... (truncated)
   ```
18. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/migrations/0038_cabling_cleanup.py:6`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 dependencies 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   dependencies = [
           ('dcim', '0160_populate_cable_ends'),
       ]
   ```
19. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/migrations/0038_cabling_cleanup.py:11`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 operations 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   operations = [
           migrations.RemoveField(
               model_name='circuittermination',
               name='_link_peer_id',
           ),
           migrations.RemoveField(
               model_name='circuittermination',
               name='_link_peer_type',
           ),
       ]
   ```
20. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:719`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'device', 'module', 'name', 'label', 'type', 'speed', 'description',
               'mark_connected', 'cable', 'cable_end', 'link_peers', 'link_peers_type', 'connected_endpoints',
               'connected_endpoints_type', 'connected_endpoints_reachable', 'tags', 'custom_fields', 'created',
               'last_updated', '_occupied',
           ]
   ```
21. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:747`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'device', 'module', 'name', 'label', 'type', 'speed', 'description',
               'mark_connected', 'cable', 'cable_end', 'link_peers', 'link_peers_type', 'connected_endpoints',
               'connected_endpoints_type', 'connected_endpoints_reachable', 'tags', 'custom_fields', 'created',
               'last_updated', '_occupied',
           ]
   ```
22. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:779`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'device', 'module', 'name', 'label', 'type', 'power_port', 'feed_leg',
               'description', 'mark_connected', 'cable', 'cable_end', 'link_peers', 'link_peers_type',
               'connected_endpoints', 'connected_endpoints_type', 'connected_endpoints_reachable', 'tags', 'custom_fields',
               'created', 'last_updated', '_occupied',
           ]
   ```
23. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:802`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'device', 'module', 'name', 'label', 'type', 'maximum_draw', 'allocated_draw',
               'description', 'mark_connected', 'cable', 'cable_end', 'link_peers', 'link_peers_type',
               'connected_endpoints', 'connected_endpoints_type', 'connected_endpoints_reachable', 'tags', 'custom_fields',
               'created', 'last_updated', '_occupied',
           ]
   ```
24. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:850`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'device', 'module', 'name', 'label', 'type', 'enabled', 'parent', 'bridge', 'lag',
               'mtu', 'mac_address', 'speed', 'duplex', 'wwn', 'mgmt_only', 'description', 'mode', 'rf_role', 'rf_channel',
               'poe_mode', 'poe_type', 'rf_channel_frequency', 'rf_channel_width', 'tx_power', 'untagged_vlan',
               'tagged_vlans', 'mark_connected', 'cable', 'cable_end', 'wireless_link', 'link_peers', 'link_peers_type',
   ... (truncated)
   ```
25. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:883`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'device', 'module', 'name', 'label', 'type', 'color', 'positions', 'description',
               'mark_connected', 'cable', 'cable_end', 'link_peers', 'link_peers_type', 'tags', 'custom_fields', 'created',
               'last_updated', '_occupied',
           ]
   ```
26. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:913`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'device', 'module', 'name', 'label', 'type', 'color', 'rear_port',
               'rear_port_position', 'description', 'mark_connected', 'cable', 'cable_end', 'link_peers',
               'link_peers_type', 'tags', 'custom_fields', 'created', 'last_updated', '_occupied',
           ]
   ```
27. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1008`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'type', 'a_terminations_type', 'a_terminations', 'b_terminations_type',
               'b_terminations', 'status', 'tenant', 'label', 'color', 'length', 'length_unit', 'tags', 'custom_fields',
               'created', 'last_updated',
           ]
   ```
28. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1073`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'cable', 'cable_end', 'termination_type', 'termination_id', 'termination'
           ]
   ```
29. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1088`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = ['id', 'path', 'is_active', 'is_complete', 'is_split']
   ```
30. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1168`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：模块或类体把 fields 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   fields = [
               'id', 'url', 'display', 'power_panel', 'rack', 'name', 'status', 'type', 'supply', 'phase', 'voltage',
               'amperage', 'max_utilization', 'comments', 'mark_connected', 'cable', 'cable_end', 'link_peers',
               'link_peers_type', 'connected_endpoints', 'connected_endpoints_type', 'connected_endpoints_reachable',
               'tags', 'custom_fields', 'created', 'last_updated', '_occupied',
           ]
   ```
   *(其余 531 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `api.django_url_pattern_changed` (`backend_contract` · 174 条 / 17 PR)

1. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/urls.py:63`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：删除路由声明 'circuit-terminations/<int:termination_a_id>/connect/<str:termination_b_type>/'。此线索不表示线上路由已 404。
   ```python
   path('circuit-terminations/<int:termination_a_id>/connect/<str:termination_b_type>/', CableCreateView.as_view(), name='circuittermination_connect', kwargs={'termination_a_type': CircuitTermination})
   ```
2. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/urls.py:59`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：新增路由声明 'cable-terminations'。此线索不表示线上路由已 404。
   ```python
   router.register('cable-terminations', views.CableTerminationViewSet)
   ```
3. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/urls.py:297`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：删除路由声明 'console-ports/<int:termination_a_id>/connect/<str:termination_b_type>/'。此线索不表示线上路由已 404。
   ```python
   path('console-ports/<int:termination_a_id>/connect/<str:termination_b_type>/', views.CableCreateView.as_view(), name='consoleport_connect', kwargs={'termination_a_type': ConsolePort})
   ```
4. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/urls.py:313`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：删除路由声明 'console-server-ports/<int:termination_a_id>/connect/<str:termination_b_type>/'。此线索不表示线上路由已 404。
   ```python
   path('console-server-ports/<int:termination_a_id>/connect/<str:termination_b_type>/', views.CableCreateView.as_view(), name='consoleserverport_connect', kwargs={'termination_a_type': ConsoleServerPort})
   ```
5. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/urls.py:329`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：删除路由声明 'power-ports/<int:termination_a_id>/connect/<str:termination_b_type>/'。此线索不表示线上路由已 404。
   ```python
   path('power-ports/<int:termination_a_id>/connect/<str:termination_b_type>/', views.CableCreateView.as_view(), name='powerport_connect', kwargs={'termination_a_type': PowerPort})
   ```
6. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/urls.py:345`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：删除路由声明 'power-outlets/<int:termination_a_id>/connect/<str:termination_b_type>/'。此线索不表示线上路由已 404。
   ```python
   path('power-outlets/<int:termination_a_id>/connect/<str:termination_b_type>/', views.CableCreateView.as_view(), name='poweroutlet_connect', kwargs={'termination_a_type': PowerOutlet})
   ```
7. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/urls.py:361`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：删除路由声明 'interfaces/<int:termination_a_id>/connect/<str:termination_b_type>/'。此线索不表示线上路由已 404。
   ```python
   path('interfaces/<int:termination_a_id>/connect/<str:termination_b_type>/', views.CableCreateView.as_view(), name='interface_connect', kwargs={'termination_a_type': Interface})
   ```
8. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/urls.py:377`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：删除路由声明 'front-ports/<int:termination_a_id>/connect/<str:termination_b_type>/'。此线索不表示线上路由已 404。
   ```python
   path('front-ports/<int:termination_a_id>/connect/<str:termination_b_type>/', views.CableCreateView.as_view(), name='frontport_connect', kwargs={'termination_a_type': FrontPort})
   ```
9. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/urls.py:393`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：删除路由声明 'rear-ports/<int:termination_a_id>/connect/<str:termination_b_type>/'。此线索不表示线上路由已 404。
   ```python
   path('rear-ports/<int:termination_a_id>/connect/<str:termination_b_type>/', views.CableCreateView.as_view(), name='rearport_connect', kwargs={'termination_a_type': RearPort})
   ```
10. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/urls.py:443`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：新增路由声明 'cables/add/'。此线索不表示线上路由已 404。
   ```python
   path('cables/add/', views.CableEditView.as_view(), name='cable_add')
   ```
11. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/urls.py:503`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：删除路由声明 'power-feeds/<int:termination_a_id>/connect/<str:termination_b_type>/'。此线索不表示线上路由已 404。
   ```python
   path('power-feeds/<int:termination_a_id>/connect/<str:termination_b_type>/', views.CableCreateView.as_view(), name='powerfeed_connect', kwargs={'termination_a_type': PowerFeed})
   ```
12. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/api/urls.py:49`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns'。此线索不表示线上路由已 404。
   ```python
   router.register('l2vpns', views.L2VPNViewSet)
   ```
13. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/api/urls.py:50`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpn-terminations'。此线索不表示线上路由已 404。
   ```python
   router.register('l2vpn-terminations', views.L2VPNTerminationViewSet)
   ```
14. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:190`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/', views.L2VPNListView.as_view(), name='l2vpn_list')
   ```
15. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:191`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/add/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/add/', views.L2VPNEditView.as_view(), name='l2vpn_add')
   ```
16. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:192`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/import/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/import/', views.L2VPNBulkImportView.as_view(), name='l2vpn_import')
   ```
17. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:193`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/edit/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/edit/', views.L2VPNBulkEditView.as_view(), name='l2vpn_bulk_edit')
   ```
18. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:194`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/delete/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/delete/', views.L2VPNBulkDeleteView.as_view(), name='l2vpn_bulk_delete')
   ```
19. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:195`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/<int:pk>/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/<int:pk>/', views.L2VPNView.as_view(), name='l2vpn')
   ```
20. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:196`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/<int:pk>/edit/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/<int:pk>/edit/', views.L2VPNEditView.as_view(), name='l2vpn_edit')
   ```
21. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:197`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/<int:pk>/delete/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/<int:pk>/delete/', views.L2VPNDeleteView.as_view(), name='l2vpn_delete')
   ```
22. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:198`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/<int:pk>/changelog/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/<int:pk>/changelog/', ObjectChangeLogView.as_view(), name='l2vpn_changelog', kwargs={'model': L2VPN})
   ```
23. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:199`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpns/<int:pk>/journal/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpns/<int:pk>/journal/', ObjectJournalView.as_view(), name='l2vpn_journal', kwargs={'model': L2VPN})
   ```
24. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:201`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpn-terminations/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpn-terminations/', views.L2VPNTerminationListView.as_view(), name='l2vpntermination_list')
   ```
25. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:202`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpn-terminations/add/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpn-terminations/add/', views.L2VPNTerminationEditView.as_view(), name='l2vpntermination_add')
   ```
26. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:203`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpn-terminations/import/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpn-terminations/import/', views.L2VPNTerminationBulkImportView.as_view(), name='l2vpntermination_import')
   ```
27. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:204`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpn-terminations/edit/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpn-terminations/edit/', views.L2VPNTerminationBulkEditView.as_view(), name='l2vpntermination_bulk_edit')
   ```
28. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:205`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpn-terminations/delete/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpn-terminations/delete/', views.L2VPNTerminationBulkDeleteView.as_view(), name='l2vpntermination_bulk_delete')
   ```
29. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:206`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpn-terminations/<int:pk>/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpn-terminations/<int:pk>/', views.L2VPNTerminationView.as_view(), name='l2vpntermination')
   ```
30. **[netbox-community/netbox#9631](https://github.com/netbox-community/netbox/pull/9631)** (`netbox_random`) — `netbox/ipam/urls.py:207`
   - PR 标题：Closes: #8157 - Add L2VPN support
   - 提示：新增路由声明 'l2vpn-terminations/<int:pk>/edit/'。此线索不表示线上路由已 404。
   ```python
   path('l2vpn-terminations/<int:pk>/edit/', views.L2VPNTerminationEditView.as_view(), name='l2vpntermination_edit')
   ```
   *(其余 144 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `data.django_destructive_migration` (`breaking_impact` · 73 条 / 8 PR)

1. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/migrations/0038_cabling_cleanup.py:12`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cable',
               name='termination_a_id',
           )
   ```
2. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/migrations/0038_cabling_cleanup.py:16`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cable',
               name='termination_a_type',
           )
   ```
3. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:21`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cable',
               name='termination_a_id',
           )
   ```
4. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:25`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cable',
               name='termination_a_type',
           )
   ```
5. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:29`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cable',
               name='termination_b_id',
           )
   ```
6. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:33`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cable',
               name='termination_b_type',
           )
   ```
7. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:37`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cable',
               name='_termination_a_device',
           )
   ```
8. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:41`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cable',
               name='_termination_b_device',
           )
   ```
9. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:51`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cablepath',
               name='destination_id',
           )
   ```
10. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:55`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cablepath',
               name='destination_type',
           )
   ```
11. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:59`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cablepath',
               name='origin_id',
           )
   ```
12. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:63`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='cablepath',
               name='origin_type',
           )
   ```
13. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:69`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='consoleport',
               name='_link_peer_id',
           )
   ```
14. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:73`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='consoleport',
               name='_link_peer_type',
           )
   ```
15. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:77`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='consoleserverport',
               name='_link_peer_id',
           )
   ```
16. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:81`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='consoleserverport',
               name='_link_peer_type',
           )
   ```
17. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:85`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='frontport',
               name='_link_peer_id',
           )
   ```
18. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:89`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='frontport',
               name='_link_peer_type',
           )
   ```
19. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:93`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='interface',
               name='_link_peer_id',
           )
   ```
20. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:97`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='interface',
               name='_link_peer_type',
           )
   ```
21. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:101`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='powerfeed',
               name='_link_peer_id',
           )
   ```
22. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:105`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='powerfeed',
               name='_link_peer_type',
           )
   ```
23. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:109`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='poweroutlet',
               name='_link_peer_id',
           )
   ```
24. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:113`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='poweroutlet',
               name='_link_peer_type',
           )
   ```
25. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:117`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='powerport',
               name='_link_peer_id',
           )
   ```
26. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:121`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='powerport',
               name='_link_peer_type',
           )
   ```
27. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:125`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='rearport',
               name='_link_peer_id',
           )
   ```
28. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0161_cabling_cleanup.py:129`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='rearport',
               name='_link_peer_type',
           )
   ```
29. **[netbox-community/netbox#16710](https://github.com/netbox-community/netbox/pull/16710)** (`netbox_random`) — `netbox/ipam/migrations/0070_vlangroup_vlan_id_ranges.py:47`
   - PR 标题：9627 use ArrayField on VLANGroup for allowed VLANs
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='vlangroup',
               name='max_vid',
           )
   ```
30. **[netbox-community/netbox#16710](https://github.com/netbox-community/netbox/pull/16710)** (`netbox_random`) — `netbox/ipam/migrations/0070_vlangroup_vlan_id_ranges.py:51`
   - PR 标题：9627 use ArrayField on VLANGroup for allowed VLANs
   - 提示：迁移调用 RemoveField。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。
   ```python
   migrations.RemoveField(
               model_name='vlangroup',
               name='min_vid',
           )
   ```
   *(其余 43 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `data.django_non_null_constraint_tightened` (`breaking_impact` · 59 条 / 5 PR)

1. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/circuits/migrations/0037_new_cabling_models.py:11`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='cablepath',
               name='path',
               field=models.JSONField(default=list),
           )
   ```
2. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0157_new_cabling_models.py:55`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='consoleport',
               name='cable_end',
               field=models.CharField(blank=True, max_length=1),
           )
   ```
3. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0157_new_cabling_models.py:60`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='consoleserverport',
               name='cable_end',
               field=models.CharField(blank=True, max_length=1),
           )
   ```
4. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0157_new_cabling_models.py:65`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='frontport',
               name='cable_end',
               field=models.CharField(blank=True, max_length=1),
           )
   ```
5. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0157_new_cabling_models.py:70`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='interface',
               name='cable_end',
               field=models.CharField(blank=True, max_length=1),
           )
   ```
6. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0157_new_cabling_models.py:75`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='powerfeed',
               name='cable_end',
               field=models.CharField(blank=True, max_length=1),
           )
   ```
7. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0157_new_cabling_models.py:80`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='poweroutlet',
               name='cable_end',
               field=models.CharField(blank=True, max_length=1),
           )
   ```
8. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0157_new_cabling_models.py:85`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='powerport',
               name='cable_end',
               field=models.CharField(blank=True, max_length=1),
           )
   ```
9. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/migrations/0157_new_cabling_models.py:90`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='rearport',
               name='cable_end',
               field=models.CharField(blank=True, max_length=1),
           )
   ```
10. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0093_device_component_ordering.py:79`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='interface',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize_interface),
           )
   ```
11. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0093_device_component_ordering.py:84`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='interfacetemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize_interface),
           )
   ```
12. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0093_device_component_ordering.py:89`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='site',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
13. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0093_device_component_ordering.py:94`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='frontporttemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
14. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0093_device_component_ordering.py:99`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='poweroutlettemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
15. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0093_device_component_ordering.py:104`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='powerporttemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
16. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0093_device_component_ordering.py:109`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='rearporttemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
17. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0093_device_component_ordering.py:114`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='rearport',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
18. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0094_device_component_template_ordering.py:75`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='interface',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize_interface),
           )
   ```
19. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0094_device_component_template_ordering.py:80`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='interfacetemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize_interface),
           )
   ```
20. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0094_device_component_template_ordering.py:85`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='site',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
21. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0094_device_component_template_ordering.py:90`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='frontporttemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
22. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0094_device_component_template_ordering.py:95`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='poweroutlettemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
23. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0094_device_component_template_ordering.py:100`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='powerporttemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
24. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0094_device_component_template_ordering.py:105`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='rearporttemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
25. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0095_primary_model_ordering.py:48`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='interfacetemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize_interface),
           )
   ```
26. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0095_primary_model_ordering.py:53`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='site',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize),
           )
   ```
27. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0096_interface_ordering.py:35`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='interface',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize_interface),
           )
   ```
28. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/migrations/0096_interface_ordering.py:40`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='interfacetemplate',
               name='_name',
               field=utilities.fields.NaturalOrderingField('target_field', blank=True, max_length=100, naturalize_function=utilities.ordering.naturalize_interface),
           )
   ```
29. **[netbox-community/netbox#14380](https://github.com/netbox-community/netbox/pull/14380)** (`netbox_targeted`) — `netbox/extras/migrations/0101_eventrule.py:127`
   - PR 标题：Closes #14361: Add a description field to Webhook model
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='webhook',
               name='description',
               field=models.CharField(blank=True, max_length=200),
           )
   ```
30. **[netbox-community/netbox#5937](https://github.com/netbox-community/netbox/pull/5937)** (`netbox_random`) — `netbox/extras/migrations/0056_sitegroup.py:12`
   - PR 标题：Closes #5892: Introduce SiteGroup model
   - 提示：迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。
   ```python
   migrations.AddField(
               model_name='configcontext',
               name='site_groups',
               field=models.ManyToManyField(blank=True, related_name='_extras_configcontext_site_groups_+', to='dcim.SiteGroup'),
           )
   ```
   *(其余 29 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `workflow.test_collaboration_gap` (`breaking_impact` · 45 条 / 45 PR)

1. **[netbox-community/netbox#3836](https://github.com/netbox-community/netbox/pull/3836)** (`netbox_random`) — `netbox/circuits/filters.py:21`
   - PR 标题：Add region and region_id filters where missing
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
2. **[netbox-community/netbox#3845](https://github.com/netbox-community/netbox/pull/3845)** (`netbox_random`) — `netbox/dcim/forms.py:706`
   - PR 标题：Fixes #3187: Elevation rack filter
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
3. **[netbox-community/netbox#3860](https://github.com/netbox-community/netbox/pull/3860)** (`netbox_random`) — `netbox/dcim/api/serializers.py:373`
   - PR 标题：Fixes #1982: Swagger NAPALM documentation
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
4. **[netbox-community/netbox#3871](https://github.com/netbox-community/netbox/pull/3871)** (`netbox_random`) — `netbox/ipam/models.py:180`
   - PR 标题：Fixes #3864: Disallow /0 masks
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
5. **[netbox-community/netbox#3879](https://github.com/netbox-community/netbox/pull/3879)** (`netbox_random`) — `netbox/dcim/constants.py:2`
   - PR 标题：Fixes #3876: Min/max values for ASN field
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
6. **[netbox-community/netbox#9695](https://github.com/netbox-community/netbox/pull/9695)** (`netbox_random`) — `netbox/circuits/tables/circuits.py:5`
   - PR 标题：Add Tenant Group column to tables #9686
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
7. **[netbox-community/netbox#9748](https://github.com/netbox-community/netbox/pull/9748)** (`netbox_random`) — `netbox/dcim/views.py:2853`
   - PR 标题：Fixes #9768: Typo fix in CableEditView
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
8. **[netbox-community/netbox#9796](https://github.com/netbox-community/netbox/pull/9796)** (`netbox_random`) — `netbox/dcim/tables/template_code.py:346`
   - PR 标题：Fixes #9794: Typo fix in REARPORT_BUTTONS template code
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
9. **[netbox-community/netbox#9826](https://github.com/netbox-community/netbox/pull/9826)** (`netbox_random`) — `netbox/virtualization/tables/virtualmachines.py:51`
   - PR 标题：Closes #9825: Add Contacts to VM table view
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
10. **[netbox-community/netbox#9850](https://github.com/netbox-community/netbox/pull/9850)** (`netbox_random`) — `netbox/dcim/views.py:2710`
   - PR 标题：Adds patterned_fields support for bulk component creation
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
11. **[netbox-community/netbox#9886](https://github.com/netbox-community/netbox/pull/9886)** (`netbox_random`) — `netbox/circuits/views.py:33`
   - PR 标题：Remove deprecated usage of prefetch_related
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
12. **[netbox-community/netbox#9940](https://github.com/netbox-community/netbox/pull/9940)** (`netbox_random`) — `netbox/netbox/tables/columns.py:10`
   - PR 标题：Fixes #9919: XSS Bypass in custom fields displayed in tables 
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
13. **[netbox-community/netbox#9981](https://github.com/netbox-community/netbox/pull/9981)** (`netbox_random`) — `netbox/netbox/tables/columns.py:421`
   - PR 标题：re-enable markdown in custom columns
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
14. **[netbox-community/netbox#16688](https://github.com/netbox-community/netbox/pull/16688)** (`netbox_random`) — `netbox/dcim/forms/bulk_import.py:1049`
   - PR 标题：Closes #16654: Missing parent in inventory item when using bulk/csv import
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
15. **[netbox-community/netbox#16713](https://github.com/netbox-community/netbox/pull/16713)** (`netbox_random`) — `netbox/netbox/forms/base.py:63`
   - PR 标题：16640 fix JSON custom field save nul
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
16. **[netbox-community/netbox#16741](https://github.com/netbox-community/netbox/pull/16741)** (`netbox_random`) — `netbox/utilities/querydict.py:58`
   - PR 标题：fix: allow cloning field value of 0
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
17. **[netbox-community/netbox#16868](https://github.com/netbox-community/netbox/pull/16868)** (`netbox_random`) — `netbox/extras/dashboard/widgets.py:254`
   - PR 标题：16867 render dashboard if widget model no longer available
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
18. **[netbox-community/netbox#16869](https://github.com/netbox-community/netbox/pull/16869)** (`netbox_random`) — `netbox/dcim/models/cables.py:91`
   - PR 标题：16357 clone tenant and type for cable
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
19. **[netbox-community/netbox#4122](https://github.com/netbox-community/netbox/pull/4122)** (`netbox_targeted`) — `netbox/dcim/managers.py:2`
   - PR 标题：Closes #3799: Remove NaturalOrderingManager
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
20. **[netbox-community/netbox#9576](https://github.com/netbox-community/netbox/pull/9576)** (`netbox_targeted`) — `netbox/dcim/models/power.py:9`
   - PR 标题：Closes #7702: Add Power feed defaults to user configurations
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
21. **[saleor/saleor#5145](https://github.com/saleor/saleor/pull/5145)** (`saleor_non_drf`) — `saleor/graphql/order/resolvers.py:20`
   - PR 标题：Add deprecate description to orders status/created arguments
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
22. **[DefectDojo/django-DefectDojo#6097](https://github.com/DefectDojo/django-DefectDojo/pull/6097)** (`defectdojo_drf`) — `dojo/tools/checkov/parser.py:22`
   - PR 标题：Bugfixing when the Checkov report has no findings
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
23. **[DefectDojo/django-DefectDojo#9813](https://github.com/DefectDojo/django-DefectDojo/pull/9813)** (`defectdojo_drf`) — `dojo/templatetags/display_tags.py:780`
   - PR 标题：Add GLSA gentoo vulnid
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
24. **[netbox-community/netbox#3232](https://github.com/netbox-community/netbox/pull/3232)** (`netbox_random`) — `netbox/dcim/forms.py:604`
   - PR 标题：Filter group by site in rack filter
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
25. **[netbox-community/netbox#3383](https://github.com/netbox-community/netbox/pull/3383)** (`netbox_random`) — `netbox/dcim/constants.py:283`
   - PR 标题：Closes #3367: Add BNC Front/Rear port types and Coaxial cable type.
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
26. **[netbox-community/netbox#3434](https://github.com/netbox-community/netbox/pull/3434)** (`netbox_random`) — `netbox/circuits/api/views.py:65`
   - PR 标题：Cache invalidation
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
27. **[netbox-community/netbox#3550](https://github.com/netbox-community/netbox/pull/3550)** (`netbox_random`) — `netbox/dcim/filters.py:3`
   - PR 标题：3259 cable filters
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
28. **[netbox-community/netbox#3604](https://github.com/netbox-community/netbox/pull/3604)** (`netbox_random`) — `netbox/extras/apps.py:24`
   - PR 标题：implements #3282 - seperate webhooks and caching redis configs
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
29. **[netbox-community/netbox#5460](https://github.com/netbox-community/netbox/pull/5460)** (`netbox_random`) — `netbox/utilities/tables.py:4`
   - PR 标题：Add support for custom fields in tables
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
30. **[netbox-community/netbox#5820](https://github.com/netbox-community/netbox/pull/5820)** (`netbox_random`) — `netbox/dcim/tables/devices.py:3`
   - PR 标题：Fix Primary IP Sorting Issues for Devices and VMs
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
   *(其余 15 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `code.deep_control_flow` (`code_smell` · 31 条 / 10 PR)

1. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/svg/cables.py:351`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for term in terminations:
                               self.draw_fanin(term, cable)
   ```
2. **[netbox-community/netbox#9850](https://github.com/netbox-community/netbox/pull/9850)** (`netbox_random`) — `netbox/netbox/views/generic/bulk_views.py:834`
   - PR 标题：Adds patterned_fields support for bulk component creation
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for obj in data['pk']:
   
                               pattern_count = len(data[f'{self.patterned_fields[0]}_pattern'])
                               for i in range(pattern_count):
                                   component_data = {
                                       self.parent_field: obj.pk
                                   }
   
                                   for field_name in self.patterned_fields:
                                       if data.get(f'{field_name}_pattern'):
   ... (truncated)
   ```
3. **[netbox-community/netbox#9850](https://github.com/netbox-community/netbox/pull/9850)** (`netbox_random`) — `netbox/netbox/views/generic/bulk_views.py:835`
   - PR 标题：Adds patterned_fields support for bulk component creation
   - 提示：控制流 for 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for i in range(pattern_count):
                                   component_data = {
                                       self.parent_field: obj.pk
                                   }
   
                                   for field_name in self.patterned_fields:
                                       if data.get(f'{field_name}_pattern'):
                                           component_data[field_name] = data[f'{field_name}_pattern'][i]
   
                                   component_data.upda
   ... (truncated)
   ```
4. **[netbox-community/netbox#9850](https://github.com/netbox-community/netbox/pull/9850)** (`netbox_random`) — `netbox/netbox/views/generic/bulk_views.py:840`
   - PR 标题：Adds patterned_fields support for bulk component creation
   - 提示：控制流 for 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for field_name in self.patterned_fields:
                                       if data.get(f'{field_name}_pattern'):
                                           component_data[field_name] = data[f'{field_name}_pattern'][i]
   ```
5. **[netbox-community/netbox#9850](https://github.com/netbox-community/netbox/pull/9850)** (`netbox_random`) — `netbox/netbox/views/generic/bulk_views.py:841`
   - PR 标题：Adds patterned_fields support for bulk component creation
   - 提示：控制流 if 的记录的嵌套深度为 8，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if data.get(f'{field_name}_pattern'):
                                           component_data[field_name] = data[f'{field_name}_pattern'][i]
   ```
6. **[DefectDojo/django-DefectDojo#6067](https://github.com/DefectDojo/django-DefectDojo/pull/6067)** (`defectdojo_drf`) — `dojo/finding/views.py:807`
   - PR 标题：[FIX] Edit Finding's mitigated time (EDITABLE_MITIGATED_DATA)
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for status in endpoint_status:
                           status.mitigated_by = form.cleaned_data.get("mitigated_by") or request.user
                           status.mitigated_time = form.cleaned_data.get("mitigated") or now
                           status.mitigated = True
                           status.last_modified = timezone.now()
                           status.save()
   ```
7. **[DefectDojo/django-DefectDojo#6452](https://github.com/DefectDojo/django-DefectDojo/pull/6452)** (`defectdojo_drf`) — `dojo/importers/reimporter/reimporter.py:90`
   - PR 标题：Fix: in reimporter, do not reactivate mitigated findings if they have the same date
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if item.mitigated.timestamp() == finding.mitigated.timestamp():
                               logger.debug("New imported finding and already existing finding have the same mitigation date, will skip as they are the same.")
                               continue
   ```
8. **[DefectDojo/django-DefectDojo#6452](https://github.com/DefectDojo/django-DefectDojo/pull/6452)** (`defectdojo_drf`) — `dojo/importers/reimporter/reimporter.py:93`
   - PR 标题：Fix: in reimporter, do not reactivate mitigated findings if they have the same date
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if item.mitigated.timestamp() != finding.mitigated.timestamp():
                               logger.debug("New imported finding and already existing finding are both mitigated but have different dates, not taking action")
                               # TODO: implement proper date-aware reimporting mechanism, if an imported finding is closed more recently than the defectdojo finding, then there might be details in the scanner that should be added
                               cont
   ... (truncated)
   ```
9. **[DefectDojo/django-DefectDojo#6452](https://github.com/DefectDojo/django-DefectDojo/pull/6452)** (`defectdojo_drf`) — `dojo/importers/reimporter/reimporter.py:142`
   - PR 标题：Fix: in reimporter, do not reactivate mitigated findings if they have the same date
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if item.mitigated:
                               # TODO: Implement a date comparison for opened defectdojo findings before closing them by reimporting, as they could be force closed by the scanner but a DD user forces it open ?
                               logger.debug('%i: closing: %i:%s:%s:%s', i, finding.id, finding, finding.component_name, finding.component_version)
                               finding.mitigated = item.mitigated
                               finding.is_mitigate
   ... (truncated)
   ```
10. **[netbox-community/netbox#3350](https://github.com/netbox-community/netbox/pull/3350)** (`netbox_random`) — `netbox/utilities/views.py:534`
   - PR 标题：Add in in-line vlan editing and Bulk vlan editing
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for obj in model.objects.filter(pk__in=pk_list):
   
                               # Update standard fields. If a field is listed in _nullify, delete its value.
                               for name in standard_fields:
                                   if name in form.nullable_fields and name in nullified_fields and isinstance(form.cleaned_data[name], QuerySet):
                                       getattr(obj, name).set([])
                                   elif name in form.nullable_f
   ... (truncated)
   ```
11. **[netbox-community/netbox#3350](https://github.com/netbox-community/netbox/pull/3350)** (`netbox_random`) — `netbox/utilities/views.py:534`
   - PR 标题：Add in in-line vlan editing and Bulk vlan editing
   - 提示：控制流 for 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for name in standard_fields:
                                   if name in form.nullable_fields and name in nullified_fields and isinstance(form.cleaned_data[name], QuerySet):
                                       getattr(obj, name).set([])
                                   elif name in form.nullable_fields and name in nullified_fields:
                                       setattr(obj, name, '' if isinstance(form.fields[name], CharField) else None)
                                   eli
   ... (truncated)
   ```
12. **[netbox-community/netbox#3350](https://github.com/netbox-community/netbox/pull/3350)** (`netbox_random`) — `netbox/utilities/views.py:534`
   - PR 标题：Add in in-line vlan editing and Bulk vlan editing
   - 提示：控制流 if 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if name in form.nullable_fields and name in nullified_fields and isinstance(form.cleaned_data[name], QuerySet):
                                       getattr(obj, name).set([])
                                   elif name in form.nullable_fields and name in nullified_fields:
                                       setattr(obj, name, '' if isinstance(form.fields[name], CharField) else None)
                                   elif isinstance(form.cleaned_data[name], QuerySet) and form.clea
   ... (truncated)
   ```
13. **[netbox-community/netbox#3350](https://github.com/netbox-community/netbox/pull/3350)** (`netbox_random`) — `netbox/utilities/views.py:536`
   - PR 标题：Add in in-line vlan editing and Bulk vlan editing
   - 提示：控制流 if 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   elif name in form.nullable_fields and name in nullified_fields:
                                       setattr(obj, name, '' if isinstance(form.fields[name], CharField) else None)
                                   elif isinstance(form.cleaned_data[name], QuerySet) and form.cleaned_data[name]:
                                       getattr(obj, name).set(form.cleaned_data[name])
                                   elif form.cleaned_data[name] not in (None, '') and not isinstance(form.clea
   ... (truncated)
   ```
14. **[netbox-community/netbox#3350](https://github.com/netbox-community/netbox/pull/3350)** (`netbox_random`) — `netbox/utilities/views.py:538`
   - PR 标题：Add in in-line vlan editing and Bulk vlan editing
   - 提示：控制流 if 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   elif isinstance(form.cleaned_data[name], QuerySet) and form.cleaned_data[name]:
                                       getattr(obj, name).set(form.cleaned_data[name])
                                   elif form.cleaned_data[name] not in (None, '') and not isinstance(form.cleaned_data[name], QuerySet):
                                       setattr(obj, name, form.cleaned_data[name])
   ```
15. **[netbox-community/netbox#3350](https://github.com/netbox-community/netbox/pull/3350)** (`netbox_random`) — `netbox/utilities/views.py:540`
   - PR 标题：Add in in-line vlan editing and Bulk vlan editing
   - 提示：控制流 if 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   elif form.cleaned_data[name] not in (None, '') and not isinstance(form.cleaned_data[name], QuerySet):
                                       setattr(obj, name, form.cleaned_data[name])
   ```
16. **[netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705)** (`netbox_targeted`) — `netbox/utilities/views.py:636`
   - PR 标题：#554: Implement object-based permissions
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for field_name, related_object_form in self.related_object_forms.items():
                               logger.debug("Processing form for related objects: {related_object_form}")
   
                               related_obj_pks = []
                               for i, rel_obj_data in enumerate(data.get(field_name, list())):
   
                                   f = related_object_form(obj, rel_obj_data)
   
                                   for subfield_name, field in f.fields.items():
   ... (truncated)
   ```
17. **[netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705)** (`netbox_targeted`) — `netbox/utilities/views.py:646`
   - PR 标题：#554: Implement object-based permissions
   - 提示：控制流 for 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for i, rel_obj_data in enumerate(data.get(field_name, list())):
   
                                   f = related_object_form(obj, rel_obj_data)
   
                                   for subfield_name, field in f.fields.items():
                                       if subfield_name not in rel_obj_data and hasattr(field, 'initial'):
                                           f.data[subfield_name] = field.initial
   
                                   if f.is_valid():
   ... (truncated)
   ```
18. **[netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705)** (`netbox_targeted`) — `netbox/utilities/views.py:646`
   - PR 标题：#554: Implement object-based permissions
   - 提示：控制流 if 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if f.is_valid():
                                       related_obj = f.save()
                                       related_obj_pks.append(related_obj.pk)
                                   else:
                                       # Replicate errors on the related object form to the primary form for display
                                       for subfield_name, errors in f.errors.items():
                                           for err in errors:
   ... (truncated)
   ```
19. **[netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705)** (`netbox_targeted`) — `netbox/utilities/views.py:658`
   - PR 标题：#554: Implement object-based permissions
   - 提示：控制流 if 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if model.objects.filter(pk__in=related_obj_pks).count() != len(related_obj_pks):
                                   raise ObjectDoesNotExist
   ```
20. **[netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705)** (`netbox_targeted`) — `netbox/utilities/views.py:858`
   - PR 标题：#554: Implement object-based permissions
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for obj in self.queryset.filter(pk__in=form.cleaned_data['pk']):
   
                               # Update standard fields. If a field is listed in _nullify, delete its value.
                               for name in standard_fields:
   
                                   try:
                                       model_field = model._meta.get_field(name)
                                   except FieldDoesNotExist:
                                       # This form field is used to modify a fie
   ... (truncated)
   ```
21. **[netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705)** (`netbox_targeted`) — `netbox/utilities/views.py:917`
   - PR 标题：#554: Implement object-based permissions
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if self.queryset.filter(pk__in=[obj.pk for obj in updated_objects]).count() != len(updated_objects):
                               raise ObjectDoesNotExist
   ```
22. **[netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705)** (`netbox_targeted`) — `netbox/utilities/views.py:1117`
   - PR 标题：#554: Implement object-based permissions
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for component_form in new_components:
                               obj = component_form.save()
                               new_objs.append(obj)
   ```
23. **[netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705)** (`netbox_targeted`) — `netbox/utilities/views.py:1122`
   - PR 标题：#554: Implement object-based permissions
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if self.queryset.filter(pk__in=[obj.pk for obj in new_objs]).count() != len(new_objs):
                               raise ObjectDoesNotExist
   ```
24. **[netbox-community/netbox#4705](https://github.com/netbox-community/netbox/pull/4705)** (`netbox_targeted`) — `netbox/utilities/views.py:1207`
   - PR 标题：#554: Implement object-based permissions
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if self.queryset.filter(pk__in=[obj.pk for obj in new_components]).count() != len(new_components):
                               raise ObjectDoesNotExist
   ```
25. **[saleor/saleor#8935](https://github.com/saleor/saleor/pull/8935)** (`saleor_non_drf`) — `saleor/plugins/manager.py:107`
   - PR 标题：Move email templates to separate model
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for channel in channels:
                               channel_configs = channel_db_configs.get(channel, {})
                               plugin = self._load_plugin(
                                   PluginClass, channel_configs, channel
                               )
                               self.plugins_per_channel[channel.slug].append(plugin)
                               self.all_plugins.append(plugin)
   ```
26. **[DefectDojo/django-DefectDojo#1704](https://github.com/DefectDojo/django-DefectDojo/pull/1704)** (`defectdojo_drf`) — `dojo/tools/blackduck_component_risk/importer.py:52`
   - PR 标题：Blackduck Component Risk (License and Security Risk)
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with io.TextIOWrapper(zip.open(full_file_name)) as f:
                               components = self.__get_components(f)
                               c_file = True
   ```
27. **[DefectDojo/django-DefectDojo#1704](https://github.com/DefectDojo/django-DefectDojo/pull/1704)** (`defectdojo_drf`) — `dojo/tools/blackduck_component_risk/importer.py:56`
   - PR 标题：Blackduck Component Risk (License and Security Risk)
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with io.TextIOWrapper(zip.open(full_file_name)) as f:
                               security_issues = self.__get_security_risks(f)
                               s_file = True
   ```
28. **[DefectDojo/django-DefectDojo#1733](https://github.com/DefectDojo/django-DefectDojo/pull/1733)** (`defectdojo_drf`) — `dojo/engagement/views.py:622`
   - PR 标题：Add endpoints to scan
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for endpoint in form.cleaned_data['endpoints']:
                           ep, created = Endpoint.objects.get_or_create(
                               protocol=endpoint.protocol,
                               host=endpoint.host,
                               path=endpoint.path,
                               query=endpoint.query,
                               fragment=endpoint.fragment,
                               product=t.engagement.product)
   
                           item.endpoints.add(ep
   ... (truncated)
   ```
29. **[DefectDojo/django-DefectDojo#1733](https://github.com/DefectDojo/django-DefectDojo/pull/1733)** (`defectdojo_drf`) — `dojo/test/views.py:697`
   - PR 标题：Add endpoints to scan
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if find:
                           finding_count += 1
                           for endpoint in item.unsaved_endpoints:
                               ep, created = Endpoint.objects.get_or_create(protocol=endpoint.protocol,
                                                                            host=endpoint.host,
                                                                            path=endpoint.path,
                                                                            quer
   ... (truncated)
   ```
30. **[DefectDojo/django-DefectDojo#1733](https://github.com/DefectDojo/django-DefectDojo/pull/1733)** (`defectdojo_drf`) — `dojo/test/views.py:697`
   - PR 标题：Add endpoints to scan
   - 提示：控制流 for 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for endpoint in form.cleaned_data['endpoints']:
                               ep, created = Endpoint.objects.get_or_create(protocol=endpoint.protocol,
                                                                            host=endpoint.host,
                                                                            path=endpoint.path,
                                                                            query=endpoint.query,
   ... (truncated)
   ```
   *(其余 1 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `api.drf_public_parameter_removed` (`backend_contract` · 10 条 / 3 PR)

1. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1051`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：序列化器 CablePathSerializer 删除字段 origin_type。此线索不表示客户端已失败。
   ```python
   origin_type = ContentTypeField(read_only=True)
   ```
2. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1052`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：序列化器 CablePathSerializer 删除字段 origin。此线索不表示客户端已失败。
   ```python
   origin = serializers.SerializerMethodField(read_only=True)
   ```
3. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1053`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：序列化器 CablePathSerializer 删除字段 destination_type。此线索不表示客户端已失败。
   ```python
   destination_type = ContentTypeField(read_only=True)
   ```
4. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1054`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：序列化器 CablePathSerializer 删除字段 destination。此线索不表示客户端已失败。
   ```python
   destination = serializers.SerializerMethodField(read_only=True)
   ```
5. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1088`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：序列化器 CablePathSerializer 的 Meta.fields 去掉 destination。此线索不表示客户端已失败。
   ```python
   fields = ['id', 'path', 'is_active', 'is_complete', 'is_split']
   ```
6. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1088`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：序列化器 CablePathSerializer 的 Meta.fields 去掉 destination_type。此线索不表示客户端已失败。
   ```python
   fields = ['id', 'path', 'is_active', 'is_complete', 'is_split']
   ```
7. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1088`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：序列化器 CablePathSerializer 的 Meta.fields 去掉 origin。此线索不表示客户端已失败。
   ```python
   fields = ['id', 'path', 'is_active', 'is_complete', 'is_split']
   ```
8. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1088`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：序列化器 CablePathSerializer 的 Meta.fields 去掉 origin_type。此线索不表示客户端已失败。
   ```python
   fields = ['id', 'path', 'is_active', 'is_complete', 'is_split']
   ```
9. **[DefectDojo/django-DefectDojo#6446](https://github.com/DefectDojo/django-DefectDojo/pull/6446)** (`defectdojo_drf`) — `dojo/api_v2/serializers.py:364`
   - PR 标题：Remove legacy authorization for changing configuration
   - 提示：序列化器 UserSerializer 的 Meta.fields 去掉 is_staff。此线索不表示客户端已失败。
   ```python
   fields = ('id', 'username', 'first_name', 'last_name', 'email', 'last_login', 'is_active', 'is_superuser', 'password', 'configuration_permissions')
   ```
10. **[DefectDojo/django-DefectDojo#1733](https://github.com/DefectDojo/django-DefectDojo/pull/1733)** (`defectdojo_drf`) — `dojo/api_v2/serializers.py:707`
   - PR 标题：Add endpoints to scan
   - 提示：序列化器 ReImportScanSerializer 删除字段 tags。此线索不表示客户端已失败。
   ```python
   tags = TagListSerializerField(required=False)
   ```

### `code.assert_in_production` (`code_smell` · 9 条 / 1 PR)

1. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1014`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：生产代码路径 netbox/dcim/api/serializers.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert side in CableEndChoices.values()
   ```
2. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/api/serializers.py:1021`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：生产代码路径 netbox/dcim/api/serializers.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert side in CableEndChoices.values()
   ```
3. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/models/cables.py:311`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：生产代码路径 netbox/dcim/models/cables.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert self.termination is not None
   ```
4. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/models/cables.py:462`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：生产代码路径 netbox/dcim/models/cables.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert all(isinstance(t, type(terminations[0])) for t in terminations[1:])
   ```
5. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/models/cables.py:471`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：生产代码路径 netbox/dcim/models/cables.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert all(t.link == link for t in terminations[1:])
   ```
6. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/models/cables.py:478`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：生产代码路径 netbox/dcim/models/cables.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert type(link) in (Cable, WirelessLink)
   ```
7. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/models/cables.py:494`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：生产代码路径 netbox/dcim/models/cables.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert all(ct.cable_end == local_cable_end for ct in local_cable_terminations[1:])
   ```
8. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/models/cables.py:516`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：生产代码路径 netbox/dcim/models/cables.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert all(rp.positions == 1 for rp in rear_ports)
   ```
9. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/models/cables.py:544`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：生产代码路径 netbox/dcim/models/cables.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert all(ct.term_side == term_side for ct in remote_terminations[1:])
   ```

### `code.swallowed_exception` (`code_smell` · 6 条 / 6 PR)

1. **[netbox-community/netbox#14328](https://github.com/netbox-community/netbox/pull/14328)** (`netbox_targeted`) — `netbox/core/forms/model_forms.py:190`
   - PR 标题：Closes #14312: Move ConfigRevision to core
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except TypeError:
                   pass
   ```
2. **[DefectDojo/django-DefectDojo#10386](https://github.com/DefectDojo/django-DefectDojo/pull/10386)** (`defectdojo_drf`) — `dojo/utils.py:2614`
   - PR 标题：Finding hash/dedupe changes
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except ModuleNotFoundError:
               pass
   ```
3. **[netbox-community/netbox#3423](https://github.com/netbox-community/netbox/pull/3423)** (`netbox_random`) — `netbox/extras/scripts.py:304`
   - PR 标题：Add custom scripting
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except AbortTransaction:
           pass
   ```
4. **[netbox-community/netbox#11518](https://github.com/netbox-community/netbox/pull/11518)** (`netbox_random`) — `netbox/netbox/tables/tables.py:211`
   - PR 标题：Closes #8184: Enable HTMX for embedded tables
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except NoReverseMatch:
                   pass
   ```
5. **[netbox-community/netbox#18364](https://github.com/netbox-community/netbox/pull/18364)** (`netbox_random`) — `netbox/core/jobs.py:76`
   - PR 标题：Closes #18362: Create a system job for census reporting
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except requests.exceptions.RequestException:
               pass
   ```
6. **[saleor/saleor#5161](https://github.com/saleor/saleor/pull/5161)** (`saleor_non_drf`) — `saleor/core/utils/random_data.py:396`
   - PR 标题：Add sample payload data anonymization
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except User.DoesNotExist:
           pass
   ```

### `data.django_signal_receiver_leak` (`backend_contract` · 6 条 / 6 PR)

1. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/signals.py:116`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：@receiver(post_delete) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_delete, sender=CableTermination)
   ```
2. **[netbox-community/netbox#16800](https://github.com/netbox-community/netbox/pull/16800)** (`netbox_random`) — `netbox/extras/signals.py:308`
   - PR 标题：Closes #15621: User notifications
   - 提示：@receiver(post_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_save)
   ```
3. **[netbox-community/netbox#5212](https://github.com/netbox-community/netbox/pull/5212)** (`netbox_targeted`) — `netbox/dcim/signals.py:95`
   - PR 标题：#4900: New model for cable paths
   - 提示：@receiver(post_delete) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_delete, sender=Cable)
   ```
4. **[netbox-community/netbox#14328](https://github.com/netbox-community/netbox/pull/14328)** (`netbox_targeted`) — `netbox/core/signals.py:27`
   - PR 标题：Closes #14312: Move ConfigRevision to core
   - 提示：@receiver(post_save) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(post_save, sender=ConfigRevision)
   ```
5. **[netbox-community/netbox#8414](https://github.com/netbox-community/netbox/pull/8414)** (`netbox_random`) — `netbox/netbox/models/features.py:233`
   - PR 标题：Closes #8392: Enable NetBox features for plugin models
   - 提示：@receiver(class_prepared) 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   receiver(class_prepared)
   ```
6. **[netbox-community/netbox#22866](https://github.com/netbox-community/netbox/pull/22866)** (`netbox_targeted`) — `netbox/extras/signals.py:69`
   - PR 标题：Closes #22835: Improve performance when provisioning new custom fields
   - 提示：信号 m2m_changed.connect 缺少 dispatch_uid。此线索不表示接收器已重复执行。
   ```python
   m2m_changed.connect(handle_cf_object_types_changed, sender=CustomField.object_types.through)
   ```

### `api.drf_viewset_action_changed` (`backend_contract` · 3 条 / 3 PR)

1. **[netbox-community/netbox#4799](https://github.com/netbox-community/netbox/pull/4799)** (`netbox_targeted`) — `netbox/extras/api/views.py:258`
   - PR 标题：2006 scripts reports background
   - 提示：ViewSet ScriptViewSet 标准动作 list added。此线索只表示本文件动作集合变化，不表示 URL 已变。
   ```python
   def list(self, request):
   
           script_content_type = ContentType.objects.get(app_label='extras', model='script')
           results = {
               r.name: r
               for r in JobResult.objects.filter(
                   obj_type=script_content_type,
                   status__in=JobResultStatusChoices.TERMINAL_STATE_CHOICES
               ).defer('data').order_by('created')
           }
   
           flat_list = []
           for script_list in get_scripts().values():
               flat_list.e
   ... (truncated)
   ```
2. **[DefectDojo/django-DefectDojo#6067](https://github.com/DefectDojo/django-DefectDojo/pull/6067)** (`defectdojo_drf`) — `dojo/api_v2/views.py:549`
   - PR 标题：[FIX] Edit Finding's mitigated time (EDITABLE_MITIGATED_DATA)
   - 提示：ViewSet FindingViewSet 新增 @action 方法 close。此线索只表示本文件动作集合变化，不表示 URL 已变。
   ```python
   def close(self, request, pk=None):
           finding = self.get_object()
   
           if request.method == 'POST':
               finding_close = serializers.FindingCloseSerializer(data=request.data)
               if finding_close.is_valid():
                   finding.is_mitigated = finding_close.validated_data['is_mitigated']
                   if settings.EDITABLE_MITIGATED_DATA:
                       finding.mitigated = finding_close.validated_data['mitigated'] or timezone.now()
   ... (truncated)
   ```
3. **[DefectDojo/django-DefectDojo#9123](https://github.com/DefectDojo/django-DefectDojo/pull/9123)** (`defectdojo_drf`) — `dojo/api_v2/views.py:1232`
   - PR 标题：Adds ruff linter, fixes unused variables errors
   - 提示：ViewSet FindingViewSet 删除 @action 方法 notes。此线索只表示本文件动作集合变化，不表示 URL 已变。
   ```python
   def notes(self, request, pk=None):
           finding = self.get_object()
           if request.method == "POST":
               new_note = serializers.AddNewNoteOptionSerializer(
                   data=request.data
               )
               if new_note.is_valid():
                   entry = new_note.validated_data["entry"]
                   private = new_note.validated_data.get("private", False)
                   note_type = new_note.validated_data.get("note_type", None)
               else:
   ... (truncated)
   ```

### `code.hardcoded_secret` (`code_smell` · 3 条 / 2 PR)

1. **[saleor/saleor#10097](https://github.com/saleor/saleor/pull/10097)** (`saleor_non_drf`) — `saleor/plugins/webhook/tests/test_webhook_protocols.py:106`
   - PR 标题：Unquote secret access when calling sqs
   - 提示：绑定 secret_key（属性赋值）的值是长度为 14 的 str 字面量。此线索只要求复核它是示例、测试夹具还是仓库中的字面量，不表示秘密已经确认，也不表示存在漏洞。
   ```python
   webhook.secret_key = "secret+/access"
   ```
2. **[saleor/saleor#5178](https://github.com/saleor/saleor/pull/5178)** (`saleor_non_drf`) — `tests/api/test_meta_mutations.py:10`
   - PR 标题：Unify meta mutations
   - 提示：绑定 PRIVATE_KEY（直接名称赋值）的值是长度为 11 的 str 字面量。此线索只要求复核它是示例、测试夹具还是仓库中的字面量，不表示秘密已经确认，也不表示存在漏洞。
   ```python
   PRIVATE_KEY = "private_key"
   ```
3. **[saleor/saleor#5178](https://github.com/saleor/saleor/pull/5178)** (`saleor_non_drf`) — `tests/api/test_meta_queries.py:5`
   - PR 标题：Unify meta mutations
   - 提示：绑定 PRIVATE_KEY（直接名称赋值）的值是长度为 11 的 str 字面量。此线索只要求复核它是示例、测试夹具还是仓库中的字面量，不表示秘密已经确认，也不表示存在漏洞。
   ```python
   PRIVATE_KEY = "private_key"
   ```

### `code.mutable_default_argument` (`code_smell` · 3 条 / 3 PR)

1. **[netbox-community/netbox#9615](https://github.com/netbox-community/netbox/pull/9615)** (`netbox_random`) — `netbox/dcim/svg/cables.py:80`
   - PR 标题：Closes #9102: Add support for multi-termination cable ends
   - 提示：函数 Connector.__init__ 参数 labels 使用可变对象 (list_display) 作为默认值。此线索不表示已发生串扰。
   ```python
   def __init__(self, start, url, color, labels=[], **extra):
           super().__init__(class_='connector', **extra)
   
           self.start = start
           self.height = PADDING * 2 + LINE_HEIGHT * len(labels) + PADDING * 2
           self.end = (start[0], start[1] + self.height)
           self.color = color or '000000'
   
           # Draw a "shadow" line to give the cable a border
           cable_shadow = Line(start=self.start, end=self.end, class_='cable-shadow')
           self.add(cable_shado
   ... (truncated)
   ```
2. **[netbox-community/netbox#17211](https://github.com/netbox-community/netbox/pull/17211)** (`netbox_random`) — `netbox/dcim/tests/test_api.py:1753`
   - PR 标题：Fixes: #15924 - Prevent API payload from allowing tagged_vlans while interface mode is set to tagged-all
   - 提示：函数 InterfaceTest._perform_interface_test_with_invalid_data 参数 invalid_data 使用可变对象 (dict_display) 作为默认值。此线索不表示已发生串扰。
   ```python
   def _perform_interface_test_with_invalid_data(self, mode: str = None, invalid_data: dict = {}):
           device = Device.objects.first()
           data = {
               'device': device.pk,
               'name': 'Interface 1',
               'type': InterfaceTypeChoices.TYPE_1GE_FIXED,
           }
           data.update({'mode': mode})
           data.update(invalid_data)
   
           response = self.client.post(self._get_list_url(), data, format='json', **self.header)
           self.assertHttpStat
   ... (truncated)
   ```
3. **[saleor/saleor#5178](https://github.com/saleor/saleor/pull/5178)** (`saleor_non_drf`) — `saleor/graphql/meta/mutations.py:22`
   - PR 标题：Unify meta mutations
   - 提示：函数 BaseMetadataMutation.__init_subclass_with_meta__ 参数 permission_map 使用可变对象 (list_display) 作为默认值。此线索不表示已发生串扰。
   ```python
   def __init_subclass_with_meta__(
           cls, arguments=None, permission_map=[], _meta=None, **kwargs,
       ):
           if not _meta:
               _meta = MetadataPermissionOptions(cls)
           if not arguments:
               arguments = {}
           fields = {"item": graphene.Field(ObjectWithMetadata)}
   
           _meta.permission_map = permission_map
   
           super().__init_subclass_with_meta__(_meta=_meta, **kwargs)
           cls._update_mutation_arguments_and_fields(arguments=argumen
   ... (truncated)
   ```

### `data.django_raw_sql_execution` (`backend_contract` · 3 条 / 3 PR)

1. **[netbox-community/netbox#16710](https://github.com/netbox-community/netbox/pull/16710)** (`netbox_random`) — `netbox/ipam/filtersets.py:945`
   - PR 标题：9627 use ArrayField on VLANGroup for allowed VLANs
   - 提示：调用 VLANGroup.objects.raw。此线索只标记原生 SQL 调用形态，供人工复核，不表示已经存在注入，也不表示这条语句不该出现。证据保留完整调用名和路径，不截取 SQL 字符串来判断它是否安全。
   ```python
   VLANGroup.objects.raw(
               f'SELECT id FROM {table_name}, unnest(vid_ranges) vid_range WHERE %s <@ vid_range',
               params=(value,)
           )
   ```
2. **[netbox-community/netbox#5212](https://github.com/netbox-community/netbox/pull/5212)** (`netbox_targeted`) — `netbox/dcim/management/commands/trace_paths.py:61`
   - PR 标题：#4900: New model for cable paths
   - 提示：调用 cursor.execute。此线索只标记原生 SQL 调用形态，供人工复核，不表示已经存在注入，也不表示这条语句不该出现。证据保留完整调用名和路径，不截取 SQL 字符串来判断它是否安全。
   ```python
   cursor.execute(sql)
   ```
3. **[netbox-community/netbox#22459](https://github.com/netbox-community/netbox/pull/22459)** (`netbox_targeted`) — `netbox/dcim/tests/test_signals.py:592`
   - PR 标题：#21355 - Handle updates to denormalized data via PostgreSQL triggers
   - 提示：调用 cursor.execute。此线索只标记原生 SQL 调用形态，供人工复核，不表示已经存在注入，也不表示这条语句不该出现。证据保留完整调用名和路径，不截取 SQL 字符串来判断它是否安全。
   ```python
   cursor.execute('SELECT tgname FROM pg_trigger WHERE NOT tgisinternal')
   ```

### `code.bare_exception` (`code_smell` · 1 条 / 1 PR)

1. **[DefectDojo/django-DefectDojo#6413](https://github.com/DefectDojo/django-DefectDojo/pull/6413)** (`defectdojo_drf`) — `dojo/db_migrations/0166_copy_sla_from_system_settings.py:21`
   - PR 标题：Per-Project SLA Config
   - 提示：捕获形式为裸 except:。裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。此线索只要求复核，不判断缺陷。
   ```python
   except:
           critical = 7
           high = 30
           medium = 90
           low = 120
   ```

### `code.unmanaged_open` (`code_smell` · 1 条 / 1 PR)

1. **[DefectDojo/django-DefectDojo#9719](https://github.com/DefectDojo/django-DefectDojo/pull/9719)** (`defectdojo_drf`) — `unittests/tools/test_checkmarx_cxflow_sast_parser.py:11`
   - PR 标题：Feature: Checkmarx Cxflow SAST parser
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open(reportFilename, encoding="utf-8")
   ```
