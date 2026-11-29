import streamlit as st
import requests
import urllib3
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import re
import time
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
st.set_page_config(page_title="独立站智能诊断小工具", page_icon="🔍", layout="wide")

if 'request_times' not in st.session_state:
    st.session_state.request_times = []

def check_rate_limit():
    now = time.time()
    st.session_state.request_times = [t for t in st.session_state.request_times if now - t < 60]
    if len(st.session_state.request_times) >= 5:
        return False
    st.session_state.request_times.append(now)
    return True

DAILY_VIBES = [
    {"day": "周一 · 元气启航", "quote": "新的一周，愿你的独立站流量如泉涌，每一个点击都化作实实在在的询盘！", "gif": "https://giphy.com"},
    {"day": "周二 · 稳步增长", "quote": "做外贸就像种树，你优化的每一个页面细节，都在为未来的大单扎根。", "gif": "https://giphy.com"},
    {"day": "周三 · 灵感迸发", "quote": "越过山丘，就是订单！愿大洋彼岸的优质买家今天正好搜到你的网站。", "gif": "https://giphy.com"},
    {"day": "周四 · 蓄势待发", "quote": "好产品值得被世界看见！祝你的品牌出海之路顺风顺水，客户越来越多！", "gif": "https://giphy.com"},
    {"day": "周五 · 收获喜悦", "quote": "又坚持了一周！愿你周末前收到一封写着 'Please send PI' 的惊喜邮件！", "gif": "https://giphy.com"},
    {"day": "周六 · 静待花开", "quote": "哪怕在休息时间，你的独立站也在 24 小时为你向全球展示实力。", "gif": "https://giphy.com"},
    {"day": "周日 · 蓄力前行", "quote": "把网站打磨得更好一点，下周的成交就会更容易一点。加油，出海人！", "gif": "https://giphy.com"}
]

st.title("🔍 跨境独立站智能诊断小工具")
st.markdown("输入独立站网址，自动从 **打开速度、SEO基建、文案规范、转化信任度** 四个维度进行免费体检。")

with st.sidebar:
    st.header("⚙️ 诊断模式选择")
    mode = st.radio("请选择你的网站类型：", ("B2B 外贸询盘站 (OEM/ODM)", "B2C 跨境零售站 (DTC)"))
    st.info("💡 **B2B模式**：重点检测企业邮箱域名一致性、行业认证(UL/ETL/CE/ISO)及询盘路径。\n\n💡 **B2C模式**：重点检测合规政策页与购物结账路径。")

url_input = st.text_input("请输入要诊断的网址 (需包含 http:// 或 https://)", placeholder="例如：https://sunscene.net")
start_btn = st.button("🚀 开始免费诊断", type="primary")

def run_diagnosis(clean_url, is_b2b):
    parsed_url = urlparse(clean_url)
    domain = parsed_url.netloc.replace("www.", "")
    ssl_valid = True
    
    status_box = st.status("正在启动智能诊断引擎...", expanded=True)
    status_box.write("1/3 正在连接目标网站并抓取网页源码...")
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    
    try:
        response = requests.get(clean_url, headers=headers, timeout=15, verify=True)
    except requests.exceptions.SSLError:
        ssl_valid = False
        try:
            response = requests.get(clean_url, headers=headers, timeout=15, verify=False)
        except Exception as e:
            status_box.update(label="连接失败", state="error")
            st.error(f"❌ 网站彻底无法连接：{e}")
            return
    except Exception as e:
        status_box.update(label="连接失败", state="error")
        st.error(f"❌ 暂时无法打开该网站，请检查网址是否拼写正确：{e}")
        return

    response.encoding = 'utf-8'
    html = response.text
    soup = BeautifulSoup(html, 'html.parser')
    text_content = soup.get_text(" ", strip=True)

    status_box.write("2/3 正在调用 Google 测速接口检测移动端加载速度...")
    perf_score, lcp_val, perf_err = None, None, None
    try:
        api_url = f"https://googleapis.com{clean_url}&strategy=mobile"
        res = requests.get(api_url, timeout=15).json()
        perf_score = int(res['lighthouseResult']['categories']['performance']['score'] * 100)
        lcp_val = res['lighthouseResult']['audits']['largest-contentful-paint']['displayValue']
    except Exception:
        perf_err = "Google测速节点当前繁忙或目标站证书异常（不影响下方网页深度诊断）"

    status_box.write("3/3 正在深度分析 SEO、文案规范与转化路径...")
    seo_issues, seo_passes = [], []
    seo_points = 25

    if parsed_url.scheme == "https" and ssl_valid:
        seo_passes.append("✅ 全站已启用有效 HTTPS 安全加密证书")
    elif parsed_url.scheme == "https" and not ssl_valid:
        seo_issues.append("🚨 【高危】SSL 安全证书已过期或配置异常！海外买家浏览器会弹出红色安全警告，请立即续签证书！")
        seo_points -= 10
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
    desc_text = desc_tag.get('content', '').strip() if desc_tag else ""
    if not desc_text:
        seo_issues.append("❌ 缺失 Meta Description 描述标签")
        seo_points -= 5
    else:
        seo_passes.append(f"✅ 已配置 Meta Description ({len(desc_text)} 字符)")

    h1_tags = soup.find_all('h1')
    if len(h1_tags) == 1:
        first_h1 = h1_tags.pop(0).text.strip()[:50]
        seo_passes.append(f"✅ H1 标签唯一且规范：`{first_h1}`")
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

    if is_b2b:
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

    if not is_b2b:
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

    status_box.update(label="✅ 诊断完成！", state="complete", expanded=False)

    perf_points = int((perf_score / 100) * 30) if perf_score is not None else 20
    total_score = max(0, min(100, perf_points + seo_points + style_points + cro_points))

    st.divider()
    st.subheader(f"📊 诊断报告：{domain}")
    
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("综合健康度", f"{total_score} / 100")
    m2.metric("移动端速度", f"{perf_score} 分" if perf_score else "N/A", f"LCP: {lcp_val}" if lcp_val else "")
    m3.metric("SEO 基础", f"{max(0, seo_points)} / 25")
    m4.metric("文本与规范", f"{max(0, style_points)} / 20")
    m5.metric("转化与信任", f"{max(0, cro_points)} / 25")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### 🚨 待优化问题清单（按优先级）")
        all_issues = seo_issues + style_issues + cro_issues
        if perf_err:
            st.info(f"ℹ️ 测速提示：{perf_err}")
        if not all_issues:
            st.success("🎉 太棒了！未检测到明显的规则违规项！")
        for item in all_issues:
            st.markdown(f"- {item}")

    with c2:
        st.markdown("### 🏆 表现良好的检测项")
        all_passes = seo_passes + style_passes + cro_passes
        for item in all_passes:
            st.markdown(f"- {item}")

    st.divider()
    today_idx = datetime.now().weekday()
    today_vibe = DAILY_VIBES.pop(today_idx)
    
    vibe_col1, vibe_col2 = st.columns(2)
    with vibe_col1:
        st.image(today_vibe["gif"], width=160)
    with vibe_col2:
        st.markdown(f"#### ✨ {today_vibe['day']}")
        st.success(f"**{today_vibe['quote']}**")
        st.caption("每天都有新气象 · 祝您的外贸事业蒸蒸日上，订单源源不断！")

if start_btn:
    if not check_rate_limit():
        st.warning("⏳ 操作太快啦！每分钟最多诊断 5 次，请休息 1 分钟后再试~")
    elif not url_input or not url_input.strip().startswith("http"):
        st.error("❌ 请输入完整的网址，必须以 http:// 或 https:// 开头哦！")
    else:
        run_diagnosis(url_input.strip(), "B2B" in mode)
