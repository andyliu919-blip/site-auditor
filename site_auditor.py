import streamlit as st
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import re
import time
from datetime import datetime

st.set_page_config(page_title="独立站智能诊断小工具", page_icon="🔍", layout="wide")

if 'request_times' not in st.session_state:
    st.session_state.request_times = []

def check_rate_limit(max_calls=3, period_seconds=60):
    now = time.time()
    st.session_state.request_times = [t for t in st.session_state.request_times if now - t < period_seconds]
    if len(st.session_state.request_times) >= max_calls:
        wait_time = int(period_seconds - (now - st.session_state.request_times[0]))
        return False, max(1, wait_time)
    st.session_state.request_times.append(now)
    return True, 0

DAILY_VIBES = [
    {
        "day": "周一 · 元气启航",
        "quote": "新的一周，愿你的独立站流量如泉涌，每一个点击都化作实实在在的询盘！",
        "gif": "https://giphy.com"
    },
    {
        "day": "周二 · 稳步增长",
        "quote": "做外贸就像种树，你优化的每一个页面细节，都在为未来的大单扎根。",
        "gif": "https://giphy.com"
    },
    {
        "day": "周三 · 灵感迸发",
        "quote": "越过山丘，就是订单！愿大洋彼岸的优质买家今天正好搜到你的网站。",
        "gif": "https://giphy.com"
    },
    {
        "day": "周四 · 蓄势待发",
        "quote": "好产品值得被世界看见！祝你的品牌出海之路顺风顺水，客户越来越多！",
        "gif": "https://giphy.com"
    },
    {
        "day": "周五 · 收获喜悦",
        "quote": "又坚持了一周！愿你周末前收到一封写着 'Please send PI' 的惊喜邮件！",
        "gif": "https://giphy.com"
    },
    {
        "day": "周六 · 静待花开",
        "quote": "哪怕在休息时间，你的独立站也在 24 小时为你向全球展示实力。",
        "gif": "https://giphy.com"
    },
    {
        "day": "周日 · 蓄力前行",
        "quote": "把网站打磨得更好一点，下周的成交就会更容易一点。加油，出海人！",
        "gif": "https://giphy.com"
    }
]

st.title("🔍 跨境独立站智能诊断小工具")
st.markdown("输入独立站网址，自动从 **打开速度、SEO基建、文案规范、转化信任度** 四个维度进行免费体检。")

with st.sidebar:
    st.header("⚙️ 诊断模式选择")
    mode = st.radio("请选择你的网站类型：", ("B2B 外贸询盘站 (OEM/ODM)", "B2C 跨境零售站 (DTC)"))
    st.info("💡 **B2B模式**：重点检测企业邮箱域名一致性、行业认证(UL/ETL/CE/ISO)及询盘路径。\n\n💡 **B2C模式**：重点检测合规政策页与购物结账路径。")

col1, col2 = st.columns([4, 1])
with col1:
    url_input = st.text_input("请输入要诊断的网址 (需包含 http:// 或 https://)", placeholder="例如：https://sunscene.net")
with col2:
    st.write("")
    st.write("")
    start_btn = st.button("🚀 开始免费诊断", use_container_width=True, type="primary")

def check_pagespeed(url):
    api_url = f"https://googleapis.com{url}&strategy=mobile"
    try:
        res = requests.get(api_url, timeout=25).json()
        score = res['lighthouseResult']['categories']['performance']['score'] * 100
        lcp = res['lighthouseResult']['audits']['largest-contentful-paint']['displayValue']
        return int(score), lcp, None
    except Exception:
        return None, None, "Google测速节点当前繁忙（不影响下方网页深度诊断）"

if start_btn:
    allowed, wait_sec = check_rate_limit(max_calls=3, period_seconds=60)
    if not allowed:
        st.warning(f"⏳ 操作太快啦！为保证大家都能顺畅使用，每分钟最多诊断 3 次，请休息 **{wait_sec} 秒** 后再试~")
        st.stop()

    if not url_input or not url_input.startswith("http"):
        st.error("❌ 请输入完整的网址，必须以 http:// 或 https:// 开头哦！")
    else:
        parsed_url = urlparse(url_input)
        domain = parsed_url.netloc.replace("www.", "")
        
        with st.spinner("正在全面扫描网页结构与速度，请稍候（约 5-15 秒）..."):
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            try:
                response = requests.get(url_input, headers=headers, timeout=15)
                response.encoding = 'utf-8'
                html = response.text
                soup = BeautifulSoup(html, 'html.parser')
                text_content = soup.get_text(" ", strip=True)
            except Exception as e:
                st.error(f"❌ 暂时无法打开该网站，请检查网址是否拼写正确：{e}")
                st.stop()

            perf_score, lcp_val, perf_err = check_pagespeed(url_input)

            seo_issues, seo_passes = [], []
            seo_points = 25

            if parsed_url.scheme == "https":
                seo_passes.append("✅ 全站已启用 HTTPS 安全加密")
            else:
                seo_issues.append("❌ 未启用 HTTPS，浏览器会提示不安全")
                seo_points -= 5

            title_tag = soup.find('title')
            title_text = title_tag.text.strip() if title_tag else ""
            if not title_text:
                seo_issues.append("❌ 缺失 Title 标题标签")
                seo_points -= 8
            elif len(title_text) > 65:
                seo_issues.append(f"⚠️ Title 过长 ({len(title_text)} 字符)：`{title_text}` —— 搜索结果会被截断，建议控制在 60 字符以内")
                seo_points -= 4
            else:
                seo_passes.append(f"✅ Title 长度适中 ({len(title_text)} 字符)：`{title_text}`")

            desc_tag = soup.find('meta', attrs={'name': 'description'})
            desc_text = desc_tag['content'].strip() if desc_tag and 'content' in desc_tag.attrs else ""
            if not desc_text:
                seo_issues.append("❌ 缺失 Meta Description 描述标签")
                seo_points -= 5
            else:
                seo_passes.append(f"✅ 已配置 Meta Description ({len(desc_text)} 字符)")

            h1_tags = soup.find_all('h1')
            if len(h1_tags) == 1:
                seo_passes.append(f"✅ H1 标签唯一且规范：`{h1_tags[0].text.strip()[:50]}`")
            elif len(h1_tags) == 0:
                seo_issues.append("❌ 页面缺失 H1 主标题标签")
                seo_points -= 5
            else:
                seo_issues.append(f"⚠️ 页面存在多个 H1 标签 (共 {len(h1_tags)} 个)，不利于搜索引擎判断核心主题")
                seo_points -= 3

            imgs = soup.find_all('img')
            if imgs:
                imgs_with_alt = [img for img in imgs if img.get('alt') and img.get('alt').strip()]
                alt_ratio = int((len(imgs_with_alt) / len(imgs)) * 100)
                if alt_ratio >= 80:
                    seo_passes.append(f"✅ 图片 Alt 属性覆盖率良好 ({alt_ratio}%，共 {len(imgs)} 张图)")
                else:
                    seo_issues.append(f"⚠️ 图片 Alt 属性覆盖率偏低 ({alt_ratio}%，有 {len(imgs)-len(imgs_with_alt)} 张图缺失 Alt 描述)")
                    seo_points -= 3

            style_issues, style_passes = [], []
            style_points = 20

            cn_chars = re.findall(r'[\u4e00-\u9fa5]+', text_content)
            if cn_chars:
                style_issues.append(f"⚠️ 检测到未翻译的中文字符残留：{', '.join(list(set(cn_chars))[:5])}")
                style_points -= 5
            else:
                style_passes.append("✅ 纯净本地化：未检测到中文字符残留")

            repeats = re.findall(r'\b(\w+)\s+\1\b', text_content, re.IGNORECASE)
            meaningful_repeats = [r for r in repeats if len(r) > 1 and r.lower() not in ['to', 'the', 'and', 'in', 'of']]
            if meaningful_repeats:
                style_issues.append(f"⚠️ 检测到连续重复词（可能是录入失误）：`{', '.join(list(set(meaningful_repeats))[:5])}`")
                style_points -= 4
            else:
                style_passes.append("✅ 文本整洁：未发现明显的连续重复词汇")

            has_w = bool(re.search(r'\b\d+\s*W\b', text_content))
            has_watt = bool(re.search(r'\b\d+\s*Watt', text_content, re.IGNORECASE))
            if has_w and has_watt:
                style_issues.append("⚠️ 功率单位格式不统一：页面同时混用了 `W` 和 `Watt`（如 45W 与 200 Watt），建议统一规范")
                style_points -= 3
            else:
                style_passes.append("✅ 参数单位格式统一")

            cro_issues, cro_passes = [], []
            cro_points = 25
            lower_html = html.lower()

            if "B2B" in mode:
                emails = list(set(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text_content)))
                if emails:
                    mismatched = [e for e in emails if domain not in e.lower()]
                    if mismatched:
                        cro_issues.append(f"❌ 品牌邮箱与网站域名不一致：当前域名 `{domain}`，但页面邮箱为 `{', '.join(mismatched)}`（易降低大客户信任感）")
                        cro_points -= 8
                    else:
                        cro_passes.append(f"✅ 企业邮箱与网站域名高度一致 (`{', '.join(emails)}`)")
                else:
                    cro_issues.append("⚠️ 页面未直接展示企业联系邮箱")
                    cro_points -= 5

                certs = [c for c in ['UL', 'ETL', 'CSA', 'CE', 'RoHS', 'FCC', 'ISO', 'IP65', 'IP67'] if re.search(rf'\b{c}\b', text_content)]
                if certs:
                    cro_passes.append(f"✅ 展示了行业安全/质量认证标识：{', '.join(certs)}")
                else:
                    cro_issues.append("⚠️ 未在首页显著位置检测到安全或工厂认证标识（如 UL, ETL, CE, ISO, IP65），B2B 买家非常看重此项")
                    cro_points -= 6

                if any(k in lower_html for k in ['quote', 'inquiry', 'inquire', 'contact']):
                    cro_passes.append("✅ 具备明确的 B2B 询盘转化入口 (Quote / Inquiry)")
                else:
                    cro_issues.append("❌ 缺少明显的询盘引导按钮")
                    cro_points -= 6

                if any(k in lower_html for k in ['download', 'catalog', 'brochure', '.pdf']):
                    cro_passes.append("✅ 提供资料/目录下载中心，符合工程与采购商习惯")
                else:
                    cro_issues.append("💡 建议增加产品目录 (Catalog PDF) 下载功能以提升留资率")
            else:
                policies = ['privacy', 'terms', 'shipping', 'refund']
                missing_policies = [p for p in policies if p not in lower_html]
                if not missing_policies:
                    cro_passes.append("✅ 欧美合规四大基础政策页齐全 (Privacy/Terms/Shipping/Refund)")
                else:
                    cro_issues.append(f"❌ 页脚疑似缺失合规政策链接：{', '.join(missing_policies)}")
                    cro_points -= 8

                if any(k in lower_html for k in ['add to cart', 'buy now', 'checkout', 'cart']):
                    cro_passes.append("✅ 具备完整的零售加购与结账路径")
                else:
                    cro_issues.append("❌ 未检测到明确的 Add to Cart / 购物车元素")
                    cro_points -= 8

