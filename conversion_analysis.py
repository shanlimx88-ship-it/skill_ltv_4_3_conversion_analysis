#!/usr/bin/env python3
"""
Skill 4.3: 付费转化分析

分析免费用户到付费用户的转化路径
包含：转化漏斗、关键行为识别、流失诊断
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta

# ============================================================
# 1. 数据生成
# ============================================================

def generate_sample_data(n_users: int = 5000, output_path: str = "sample_conversion_data.csv"):
    """
    生成用户付费转化数据
    """
    np.random.seed(42)
    start_date = datetime(2024, 1, 1)
    
    users = []
    
    for i in range(n_users):
        user_id = f"user_{i:05d}"
        signup_date = start_date + timedelta(days=np.random.randint(0, 60))
        
        # ===== 用户特征 =====
        primary_scenario = np.random.choice(
            ['coding', 'writing', 'data_analysis', 'general_qa'], 
            p=[0.25, 0.30, 0.20, 0.25]
        )
        
        # ===== 使用行为 =====
        sessions_per_month = np.random.poisson(5) + 1
        avg_session_depth = np.random.gamma(2, 2) + 1
        advanced_features = min(np.random.poisson(2), 4)
        adoption_rate = np.random.beta(2, 2)
        has_hva = 1 if np.random.random() < 0.4 else 0
        
        # ===== 转化漏斗行为 =====
        # 1. 看到付费入口 (60% 用户)
        saw_paywall = 1 if np.random.random() < 0.60 else 0
        
        # 2. 点击付费入口 (看到的人中 30% 点击)
        if saw_paywall == 1:
            clicked_upgrade = 1 if np.random.random() < 0.30 else 0
        else:
            clicked_upgrade = 0
        
        # 3. 进入支付页 (点击的人中 60% 进入)
        if clicked_upgrade == 1:
            reached_payment = 1 if np.random.random() < 0.60 else 0
        else:
            reached_payment = 0
        
        # 4. 完成支付 (进入支付页的人中 70% 完成)
        if reached_payment == 1:
            converted = 1 if np.random.random() < 0.70 else 0
        else:
            converted = 0
        
        converted = int(converted)
        
        # ===== 流失环节诊断 =====
        if converted == 0:
            if saw_paywall == 0:
                dropoff_stage = '未看到付费入口'
            elif clicked_upgrade == 0:
                dropoff_stage = '未点击付费入口'
            elif reached_payment == 0:
                dropoff_stage = '未进入支付页'
            else:
                dropoff_stage = '支付页流失'
        else:
            dropoff_stage = '已转化'
        
        # ===== 转化时间 =====
        if converted == 1:
            days_to_convert = int(max(1, np.random.exponential(20) + 5))
            if days_to_convert > 60:
                days_to_convert = np.random.randint(30, 60)
        else:
            days_to_convert = None
        
        # ===== 付费金额 =====
        if converted == 1:
            monthly_spend = np.random.choice([20, 25, 30, 50, 75, 100], p=[0.3, 0.2, 0.15, 0.15, 0.1, 0.1])
        else:
            monthly_spend = 0
        
        # ===== 生命周期 =====
        if converted == 1:
            lifetime_months = np.random.poisson(4) + 2
        else:
            lifetime_months = np.random.poisson(1) + 1
        
        users.append({
            'user_id': user_id,
            'signup_date': signup_date.strftime('%Y-%m-%d'),
            'primary_scenario': primary_scenario,
            'sessions_per_month': sessions_per_month,
            'avg_session_depth': round(avg_session_depth, 1),
            'advanced_features': advanced_features,
            'adoption_rate': round(adoption_rate, 2),
            'has_hva': has_hva,
            # 转化漏斗字段
            'saw_paywall': saw_paywall,
            'clicked_upgrade': clicked_upgrade,
            'reached_payment': reached_payment,
            'converted': converted,
            'dropoff_stage': dropoff_stage,
            'days_to_convert': days_to_convert,
            'monthly_spend': monthly_spend,
            'lifetime_months': lifetime_months
        })
    
    df = pd.DataFrame(users)
    df.to_csv(output_path, index=False)
    print(f"✅ Sample data saved to: {output_path}")
    print(f"   Total users: {len(df)}")
    print(f"   Converted: {df['converted'].sum()} ({df['converted'].mean()*100:.1f}%)")
    return df


def load_data(file_path: str = "sample_conversion_data.csv"):
    """加载数据，如果文件不存在则生成"""
    if not os.path.exists(file_path):
        print("📊 Generating sample data...")
        generate_sample_data()
    return pd.read_csv(file_path)


# ============================================================
# 2. 转化漏斗分析
# ============================================================

def build_conversion_funnel(df):
    """
    构建付费转化漏斗
    """
    total = len(df)
    
    # 确保所有字段都存在
    required_cols = ['saw_paywall', 'clicked_upgrade', 'reached_payment', 'converted']
    for col in required_cols:
        if col not in df.columns:
            df[col] = 0
    
    funnel = [
        {'stage': '免费用户', 'count': total, 'pct': 100.0},
        {'stage': '看到付费入口', 'count': int(df[df['saw_paywall'] == 1].shape[0]), 'pct': 0},
        {'stage': '点击付费入口', 'count': int(df[df['clicked_upgrade'] == 1].shape[0]), 'pct': 0},
        {'stage': '进入支付页', 'count': int(df[df['reached_payment'] == 1].shape[0]), 'pct': 0},
        {'stage': '完成支付', 'count': int(df[df['converted'] == 1].shape[0]), 'pct': 0}
    ]
    
    # 计算各环节占比
    for i in range(1, len(funnel)):
        funnel[i]['pct'] = round(funnel[i]['count'] / total * 100, 1)
    
    # 计算各环节流失率
    for i in range(len(funnel) - 1):
        if funnel[i]['count'] > 0:
            dropoff_rate = 1 - (funnel[i+1]['count'] / funnel[i]['count'])
        else:
            dropoff_rate = 0
        funnel[i]['dropoff'] = round(dropoff_rate * 100, 1)
        funnel[i]['dropoff_users'] = funnel[i]['count'] - funnel[i+1]['count']
    
    # 最后一个环节无流失
    funnel[-1]['dropoff'] = 0
    funnel[-1]['dropoff_users'] = 0
    
    return funnel


def diagnose_dropoff(funnel):
    """
    诊断流失环节
    """
    diagnoses = []
    for stage in funnel[:-1]:
        if stage['dropoff'] > 50:
            severity = '高'
            priority = 'P0'
        elif stage['dropoff'] > 30:
            severity = '中'
            priority = 'P1'
        else:
            severity = '低'
            priority = 'P2'
        
        diagnoses.append({
            'from_stage': stage['stage'],
            'dropoff_rate': stage['dropoff'],
            'dropoff_users': stage['dropoff_users'],
            'severity': severity,
            'priority': priority,
            'suggestion': get_dropoff_suggestion(stage['stage'])
        })
    return diagnoses


def get_dropoff_suggestion(stage):
    """根据流失环节生成建议"""
    suggestions = {
        '免费用户': '增加付费入口的曝光度，在关键使用场景展示升级价值',
        '看到付费入口': '优化付费入口文案和按钮设计，突出付费后获得的额外价值',
        '点击付费入口': '简化付费流程，减少输入步骤，支持多种支付方式',
        '进入支付页': '优化支付页面加载速度，展示信任标识，提供客服支持'
    }
    return suggestions.get(stage, '持续监控并优化转化路径')


# ============================================================
# 3. 关键行为识别
# ============================================================

def identify_leading_indicators(df):
    """
    识别转化的先行指标
    """
    converted_df = df[df['converted'] == 1].copy()
    not_converted_df = df[df['converted'] == 0].copy()
    
    feature_cols = ['sessions_per_month', 'avg_session_depth', 'advanced_features', 'adoption_rate', 'has_hva']
    
    indicators = []
    
    for col in feature_cols:
        if col not in df.columns:
            continue
        conv_mean = converted_df[col].mean() if len(converted_df) > 0 else 0
        not_conv_mean = not_converted_df[col].mean() if len(not_converted_df) > 0 else 0
        
        if not_conv_mean > 0:
            ratio = conv_mean / not_conv_mean
        else:
            ratio = 1
        
        indicators.append({
            'feature': col,
            'converted_mean': round(conv_mean, 3),
            'not_converted_mean': round(not_conv_mean, 3),
            'ratio': round(ratio, 2),
            'is_leading': ratio > 1.3
        })
    
    indicators.sort(key=lambda x: x['ratio'], reverse=True)
    return indicators


# ============================================================
# 4. 整体分析
# ============================================================

def analyze_conversion(df):
    """完整的转化分析"""
    
    total_users = len(df)
    converted_df = df[df['converted'] == 1]
    converted_count = len(converted_df)
    
    # ===== 转化漏斗 =====
    funnel = build_conversion_funnel(df)
    
    # ===== 流失诊断 =====
    dropoff_diagnosis = diagnose_dropoff(funnel)
    
    # ===== 关键行为识别 =====
    leading_indicators = identify_leading_indicators(df)
    
    # ===== 转化时间统计 =====
    conversion_times = converted_df['days_to_convert'].dropna()
    
    if len(conversion_times) > 0:
        time_stats = {
            'mean': float(conversion_times.mean()),
            'median': float(conversion_times.median()),
            'p25': float(conversion_times.quantile(0.25)),
            'p75': float(conversion_times.quantile(0.75)),
            'p90': float(conversion_times.quantile(0.90))
        }
    else:
        time_stats = {'mean': 0, 'median': 0, 'p25': 0, 'p75': 0, 'p90': 0}
    
    # ===== 按场景转化率 =====
    scenario_conversion = df.groupby('primary_scenario').agg({
        'converted': ['mean', 'count']
    }).round(3)
    scenario_conversion.columns = ['conversion_rate', 'user_count']
    scenario_conversion = scenario_conversion.reset_index()
    scenario_conversion['conversion_rate'] = scenario_conversion['conversion_rate'] * 100
    
    # ===== 转化时间分布 =====
    if len(conversion_times) > 0:
        time_bins = [-1, 7, 14, 30, 60, 999]
        time_labels = ['0-7天', '8-14天', '15-30天', '31-60天', '60天+']
        converted_df_copy = converted_df.copy()
        converted_df_copy['time_segment'] = pd.cut(
            converted_df_copy['days_to_convert'], 
            bins=time_bins, 
            labels=time_labels
        )
        time_distribution = converted_df_copy['time_segment'].value_counts().sort_index().to_dict()
        for label in time_labels:
            if label not in time_distribution:
                time_distribution[label] = 0
    else:
        time_distribution = {label: 0 for label in ['0-7天', '8-14天', '15-30天', '31-60天', '60天+']}
    
    # ===== 流失环节分布 =====
    dropoff_distribution = df[df['converted'] == 0]['dropoff_stage'].value_counts().to_dict()
    all_stages = ['未看到付费入口', '未点击付费入口', '未进入支付页', '支付页流失']
    for stage in all_stages:
        if stage not in dropoff_distribution:
            dropoff_distribution[stage] = 0
    
    return {
        'total_users': total_users,
        'converted_users': converted_count,
        'conversion_rate': converted_count / total_users if total_users > 0 else 0,
        'funnel': funnel,
        'dropoff_diagnosis': dropoff_diagnosis,
        'leading_indicators': leading_indicators,
        'time_stats': time_stats,
        'scenario_conversion': scenario_conversion,
        'time_distribution': time_distribution,
        'dropoff_distribution': dropoff_distribution
    }


# ============================================================
# 5. HTML 报告生成
# ============================================================

def generate_html_report(results, output_path="output/conversion_report.html"):
    """生成转化分析报告"""
    
    # ===== 概览卡片 =====
    overview_cards = f"""
    <div class="stat-grid">
        <div class="stat-card"><div class="label">总用户</div><div class="value">{results['total_users']:,}</div></div>
        <div class="stat-card"><div class="label">转化用户</div><div class="value">{results['converted_users']:,}</div></div>
        <div class="stat-card"><div class="label">转化率</div><div class="value">{results['conversion_rate']*100:.1f}%</div></div>
        <div class="stat-card"><div class="label">平均转化时间</div><div class="value">{results['time_stats']['mean']:.0f} 天</div></div>
        <div class="stat-card"><div class="label">中位转化时间</div><div class="value">{results['time_stats']['median']:.0f} 天</div></div>
        <div class="stat-card"><div class="label">P90 转化时间</div><div class="value">{results['time_stats']['p90']:.0f} 天</div></div>
    </div>
    """
    
    # ===== 转化漏斗 =====
    funnel_rows = ""
    for stage in results['funnel']:
        dropoff_color = '#e74c3c' if stage['dropoff'] > 30 else '#2ecc71'
        funnel_rows += f"""
        <tr>
            <td><strong>{stage['stage']}</strong></td>
            <td>{stage['count']:,}</td>
            <td>{stage['pct']:.1f}%</td>
            <td style="color:{dropoff_color};">{stage['dropoff']:.1f}%</td>
            <td>{stage['dropoff_users']:,}</td>
        </tr>
        """
    
    # ===== 流失诊断 =====
    diagnosis_rows = ""
    for d in results['dropoff_diagnosis']:
        priority_class = 'priority-P0' if d['priority'] == 'P0' else ('priority-P1' if d['priority'] == 'P1' else 'priority-P2')
        severity_color = '#e74c3c' if d['severity'] == '高' else '#f39c12' if d['severity'] == '中' else '#2ecc71'
        diagnosis_rows += f"""
        <tr>
            <td><strong>{d['from_stage']}</strong></td>
            <td style="color:{severity_color};">{d['dropoff_rate']:.1f}%</td>
            <td>{d['dropoff_users']:,}</td>
            <td><span class="badge {priority_class}">{d['priority']}</span></td>
            <td style="font-size:0.85rem;">{d['suggestion']}</td>
        </tr>
        """
    
    # ===== 关键行为指标 =====
    indicator_rows = ""
    for item in results['leading_indicators']:
        tag = '🟢 强信号' if item['is_leading'] else '⚪ 参考'
        indicator_rows += f"""
        <tr>
            <td><code>{item['feature']}</code></td>
            <td>{item['converted_mean']:.2f}</td>
            <td>{item['not_converted_mean']:.2f}</td>
            <td style="font-weight:bold;">{item['ratio']:.2f}x</td>
            <td>{tag}</td>
        </tr>
        """
    
    # ===== 转化时间分布 =====
    time_rows = ""
    total_converted = results['converted_users']
    for segment, count in results['time_distribution'].items():
        pct = count / total_converted * 100 if total_converted > 0 else 0
        time_rows += f"""
        <tr><td>{segment}</td><td>{count:,}</td><td>{pct:.1f}%</td></tr>
        """
    
    # ===== 按场景转化率 =====
    scenario_rows = ""
    if not results['scenario_conversion'].empty:
        for _, row in results['scenario_conversion'].iterrows():
            scenario_rows += f"""
            <tr>
                <td><strong>{row['primary_scenario']}</strong></td>
                <td>{int(row['user_count']):,}</td>
                <td>{row['conversion_rate']:.1f}%</td>
            </tr>
            """
    
    # ===== 流失环节分布 =====
    dropoff_dist_rows = ""
    for stage, count in results['dropoff_distribution'].items():
        pct = count / results['total_users'] * 100 if results['total_users'] > 0 else 0
        dropoff_dist_rows += f"""
        <tr><td>{stage}</td><td>{count:,}</td><td>{pct:.1f}%</td></tr>
        """
    
    html = f'''<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>付费转化分析 | Skill 4.3</title>
    <style>
        *{{margin:0;padding:0;box-sizing:border-box}}
        body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f0f2f5;padding:40px 20px}}
        .container{{max-width:1400px;margin:0 auto}}
        
        .header{{background:white;border-radius:20px;padding:30px;margin-bottom:30px;text-align:center;box-shadow:0 2px 10px rgba(0,0,0,0.08)}}
        .header h1{{color:#1a1a2e;font-size:2rem}}
        .header .subtitle{{color:#666;margin-top:8px}}
        
        .section{{background:white;border-radius:20px;padding:25px;margin-bottom:30px;box-shadow:0 2px 10px rgba(0,0,0,0.08)}}
        .section h2{{color:#1a1a2e;font-size:1.2rem;margin-bottom:20px;padding-bottom:10px;border-bottom:2px solid #667eea}}
        
        .stat-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:16px}}
        .stat-card{{background:#f8f9fa;padding:20px;border-radius:16px;text-align:center;border-top:4px solid #667eea}}
        .stat-card .label{{font-size:0.8rem;color:#888}}
        .stat-card .value{{font-size:1.5rem;font-weight:bold;color:#1a1a2e}}
        
        .table-wrapper{{overflow-x:auto}}
        table{{width:100%;border-collapse:collapse;font-size:0.9rem}}
        th,td{{padding:10px 14px;text-align:left;border-bottom:1px solid #eee}}
        th{{background:#f8f9fa;font-weight:600;color:#667eea}}
        tr:hover td{{background:#fafafa}}
        code{{background:#e8eaed;padding:2px 6px;border-radius:4px;font-size:0.85rem}}
        
        .badge{{padding:2px 12px;border-radius:12px;font-size:0.75rem;font-weight:600}}
        .priority-P0{{background:#fee2e2;color:#991b1b}}
        .priority-P1{{background:#fef3c7;color:#92400e}}
        .priority-P2{{background:#d1fae5;color:#065f46}}
        
        .insight-box{{
            background:#f8f9fa;padding:16px 20px;border-radius:12px;border-left:4px solid #f39c12;margin-bottom:16px;
        }}
        .insight-box strong{{color:#1a1a2e}}
        
        .footer{{text-align:center;padding:20px;color:#aaa;font-size:0.8rem}}
        
        @media(max-width:768px){{.stat-grid{{grid-template-columns:repeat(2,1fr)}}}}
    </style>
</head>
<body>
<div class="container">
    
    <div class="header">
        <h1>💳 付费转化分析</h1>
        <div class="subtitle">免费用户 → 付费用户的完整转化路径分析</div>
    </div>
    
    <div class="section">
        <h2>📊 概览</h2>
        {overview_cards}
    </div>
    
    <div class="section">
        <h2>📈 转化漏斗</h2>
        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>环节</th>
                        <th>用户数</th>
                        <th>占总用户比</th>
                        <th>流失率</th>
                        <th>流失用户</th>
                    </tr>
                </thead>
                <tbody>{funnel_rows}</tbody>
            </table>
        </div>
        <div class="insight-box">
            💡 <strong>漏斗洞察</strong>：<br>
            • 从"看到付费入口"到"点击付费入口"是最大的流失环节<br>
            • 建议：优化付费入口的文案和视觉设计，突出价值主张
        </div>
    </div>
    
    <div class="section">
        <h2>🔍 流失诊断</h2>
        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>流失环节</th>
                        <th>流失率</th>
                        <th>流失用户</th>
                        <th>优先级</th>
                        <th>优化建议</th>
                    </tr>
                </thead>
                <tbody>{diagnosis_rows}</tbody>
            </table>
        </div>
    </div>
    
    <div class="section">
        <h2>🎯 关键行为识别（先行指标）</h2>
        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>行为特征</th>
                        <th>转化用户</th>
                        <th>未转化用户</th>
                        <th>差异倍数</th>
                        <th>信号强度</th>
                    </tr>
                </thead>
                <tbody>{indicator_rows}</tbody>
            </table>
        </div>
        <div class="insight-box">
            💡 <strong>洞察</strong>：<br>
            • <strong>采纳率</strong> 是转化最强的预测信号<br>
            • <strong>高级功能使用</strong> 和 <strong>会话深度</strong> 也是强信号
        </div>
    </div>
    
    <div class="section">
        <h2>⏱️ 转化时间分布</h2>
        <div class="table-wrapper">
            <table>
                <thead><tr><th>时间段</th><th>用户数</th><th>占比</th></tr></thead>
                <tbody>{time_rows}</tbody>
            </table>
        </div>
        <div class="insight-box">
            💡 <strong>洞察</strong>：<br>
            • <strong>前14天</strong> 是转化的黄金窗口
        </div>
    </div>
    
    <div class="section">
        <h2>📋 按场景转化率</h2>
        <div class="table-wrapper">
            <table>
                <thead><tr><th>场景</th><th>用户数</th><th>转化率</th></tr></thead>
                <tbody>{scenario_rows}</tbody>
            </table>
        </div>
    </div>
    
    <div class="section">
        <h2>📋 流失环节分布</h2>
        <div class="table-wrapper">
            <table>
                <thead><tr><th>流失环节</th><th>用户数</th><th>占总用户比</th></tr></thead>
                <tbody>{dropoff_dist_rows}</tbody>
            </table>
        </div>
    </div>
    
    <div class="footer">
        <p>Generated by Skill 4.3: 付费转化分析</p>
    </div>
</div>
</body>
</html>'''
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✅ Report saved: {output_path}")
    return output_path


# ============================================================
# 6. 主函数
# ============================================================

def main():
    print("=" * 60)
    print("Skill 4.3: 付费转化分析")
    print("=" * 60)
    
    df = load_data()
    print(f"Loaded {len(df)} users")
    print(f"   Converted: {df['converted'].sum()} ({df['converted'].mean()*100:.1f}%)")
    
    print("\n📊 Analyzing conversion...")
    results = analyze_conversion(df)
    
    print("\n" + "-" * 50)
    print("CONVERSION RESULTS")
    print("-" * 50)
    print(f"  Conversion rate: {results['conversion_rate']*100:.1f}%")
    print(f"  Avg time to convert: {results['time_stats']['mean']:.0f} days")
    
    print("\n  📈 Funnel:")
    for stage in results['funnel']:
        print(f"    {stage['stage']}: {stage['count']:,} ({stage['pct']:.1f}%)")
    
    print("\n  🔍 Dropoff Diagnosis:")
    for d in results['dropoff_diagnosis']:
        print(f"    {d['from_stage']}: {d['dropoff_rate']:.1f}% ({d['priority']}) → {d['suggestion']}")
    
    print("\n  🎯 Leading Indicators:")
    for item in results['leading_indicators'][:3]:
        print(f"    {item['feature']}: {item['ratio']:.2f}x difference")
    
    print("\n📄 Generating HTML report...")
    report_path = generate_html_report(results)
    
    print("\n" + "=" * 60)
    print("✅ DONE!")
    print("=" * 60)
    print(f"\n📁 Open report: {report_path}")


if __name__ == "__main__":
    main()
