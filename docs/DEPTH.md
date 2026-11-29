# 客服跨语知识检索

- 领域：AI/ML - 搜索与推荐
- 规模：小型
- 使用者与场景：宽带坐席根据账户产品、地区和故障上下文，把混用中文、英文简称的来电描述转换成可向客户口播的服务指引。

## 功能模块

| 模块 | 使用者动作 | 入口 | 核心文件 | 测试 |
|---|---|---|---|---|
| M1 来电意图识别 | 用短语、否定词和症状明确检索意图 | `relayaccess.service_intent.run` | `src/relayaccess/service_intent/service.py` `src/relayaccess/service_intent/contracts.py` `src/relayaccess/service_intent/speech.py` | `tests/test_service_intent.py` |
| M2 知识通告快照 | 在当班时点冻结作废、紧急替换和定时发布 | `relayaccess.bulletin_versions.run` | `src/relayaccess/bulletin_versions/service.py` `src/relayaccess/bulletin_versions/contracts.py` `src/relayaccess/bulletin_versions/timeslice.py` | `tests/test_bulletin_versions.py` |
| M3 产品与地区适用性 | 核验产品、频道、地区和客户权限的交集 | `relayaccess.entitlement.run` | `src/relayaccess/entitlement/service.py` `src/relayaccess/entitlement/contracts.py` `src/relayaccess/entitlement/scope.py` | `tests/test_entitlement.py` |
| M4 跨语混合召回 | 分别计算口语字符覆盖和领域词条交集 | `relayaccess.bilingual_recall.run` | `src/relayaccess/bilingual_recall/service.py` `src/relayaccess/bilingual_recall/contracts.py` `src/relayaccess/bilingual_recall/language_lanes.py` | `tests/test_bilingual_recall.py` |
| M5 信心分与坐席澄清 | 依据实际标注核验融合分，低证据时建议追问 | `relayaccess.answer_selection.run` | `src/relayaccess/answer_selection/service.py` `src/relayaccess/answer_selection/contracts.py` `src/relayaccess/answer_selection/calibration.py` | `tests/test_answer_selection.py` |
| M6 口播证据与交班摘要 | 复核权限裁剪和证据版本后输出话术及追问 | `relayaccess.support_proof.run` | `src/relayaccess/support_proof/service.py` `src/relayaccess/support_proof/contracts.py` `src/relayaccess/support_proof/record.py` | `tests/test_support_proof.py` |
| M7 来电追问工作台 | 证据不足时选一条追问，答复后重算口播或转人工 | `relayaccess.follow_up.build_state` | `src/relayaccess/follow_up/service.py` `src/relayaccess/follow_up/ranking.py` `src/relayaccess/follow_up/probe.py` `src/relayaccess/follow_up/outcomes.py` | `tests/test_follow_up.py` |

## 陷阱登记

| TRAP | 现象 | 简化实现的错误 | 处理方式 | 处理位置 | 测试 |
|---|---|---|---|---|---|
| TRAP-22 | 同一症状多语表述 | 同义匹配反复加分 | 按确定性症状 ID 归并 | `src/relayaccess/service_intent/speech.py` | `tests/test_service_intent.py::test_bilingual_synonyms_merge` |
| TRAP-42 | 晚发布通告追溯生效 | 历史来电引用坐席当时不能看到的处理方案 | 发布和生效时点均先于来电 | `src/relayaccess/bulletin_versions/timeslice.py` | `tests/test_bulletin_versions.py::test_future_announcement_visible_never_in_history` |
| TRAP-53 | 无关长短话术混批 | 同一脚本相似分随候选文档改变 | 逐脚本和来电脱钩计算向量范数 | `src/relayaccess/bilingual_recall/language_lanes.py` | `tests/test_bilingual_recall.py::test_sequence_batch_cannot_shift_target_scores` |
| TRAP-44 | 关键词看似高相似但未确认症状 | 置信度很高就直接照读脚本 | 历史质量校准与症状拒识双重门槛 | `src/relayaccess/answer_selection/calibration.py` | `tests/test_answer_selection.py::test_out_of_domain_high_lexical_refuses` |
| TRAP-43 | 复核集合无正例 | 混算召回率抬高平均值 | 单列无已验正例和未知召回率 | `src/relayaccess/support_proof/record.py` | `tests/test_support_proof.py::test_empty_expectation_is_undefined` |
| TRAP-61 | 越权公告混入追问选题 | 把客户无权使用的公告症状当作追问，口播暴露内部凭据 | 追问候选只取自权限阶段裁剪后的授权集合，越权与未获准公告不参与选题 | `src/relayaccess/follow_up/probe.py` | `tests/test_follow_up.py::test_out_of_scope_bulletin_never_enters_question_pool` |
| TRAP-62 | 客户否认后仍追问同一症状 | 依赖被否定症状的公告继续留在口播候选，反复纠缠客户 | 否定症状从追问池移除，依赖公告退出口播；无可问即转人工 | `src/relayaccess/follow_up/ranking.py` | `tests/test_follow_up.py::test_denied_symptom_removes_dependent_bulletins_from_reading_pool` |
| TRAP-63 | 只按词面相似选追问 | 选了答没有就无路可走的症状，单次追问浪费在低覆盖问题上 | 对每个症状预演答有/答无两侧仍可指引的公告数，结合首选公告针对性排序 | `src/relayaccess/follow_up/ranking.py` | `tests/test_follow_up.py::test_question_ranking_combines_guidance_on_both_branches` |

## 对账与不变量

每个场景按同一顺序执行模块。涉及时点或授权的限制优先执行。测试逐项核对返回证据、拒绝原因、稳定排序和平局。
