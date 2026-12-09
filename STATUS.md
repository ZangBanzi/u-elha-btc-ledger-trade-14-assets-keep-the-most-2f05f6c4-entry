# STATUS: ready

竞赛：BTC Ledger: Trade 14 Assets, Keep the Most BTC（btc-ledger/v1，奖金 $50，截止 2026-12-11T12:00Z）
费用：entry_fee = null（免费）
说明：setup 已把 14 资产收窄为实际记录的 ETH/SOL/RAY 对 BTC；评分 = Final BTC × (1 − 最差回撤)，
在报名关闭后由官方用其记录的 72h K线统一回放——**不需要我方实时运行**，条目即 bot 仓库。

## 实现
main.py：EMA(6/18) 趋势交叉入场（每资产 30% 仓位）、反向交叉出场、8% 移动止损 + 6% 硬止损；
挂单成交判定与回放规则一致（下一根恰隔 15min 才算成交）。STRATEGY.md 已按 deliverable 要求补齐（check 复查 pass）。

## 本地验证（kit dev 数据集 72h 本地模拟回放）
- hold：score 1.000（0 笔）
- momentum 基线：final 0.788 / 回撤 21.2% / score 0.621（440 笔）
- 本 bot：final 1.015 / 回撤 6.6% / score 0.949（47 笔）
- commit: 458c1493c277792b9ab29a2d30df7f86a948caa3（工作区干净）

## check 结果（kit CLI，不带 transcripts）
- competition_open / snapshot / license_osi / entrypoint：pass
- transcripts_present：fail（预期内——bundle 由主会话在提交阶段统一生成，本批不做）
- repo_* / commit_in_repo / duplicate_snapshot：submission 阶段校验（尚未建仓）

## 待主会话处理
- 生成 transcript bundle → 建 GitHub 公开仓库 ZangBanzi/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4-entry → 设置 About → submit
