import streamlit as st
import asyncio
from datetime import datetime
from pathlib import Path
import os

from supabase import create_client, Client

# Supabase 연결 (st.secrets 또는 환경변수)
@st.cache_resource
def get_db() -> Client:
    """Supabase 클라이언트 (Streamlit Cloud 또는 로컬)"""
    try:
        # Streamlit Cloud secrets
        url = st.secrets["supabase"]["url"]
        key = st.secrets["supabase"]["key"]
    except:
        # 로컬 환경변수
        from dotenv import load_dotenv
        load_dotenv()
        url = os.getenv("SUPABASE_URL", "")
        key = os.getenv("SUPABASE_KEY", "")

    if not url or not key:
        st.error("Supabase 연결 정보가 없습니다. secrets.toml 또는 .env 파일을 확인하세요.")
        st.stop()

    return create_client(url, key)


# OpenAI 설정 (에이전트용)
def setup_openai():
    """OpenAI API 키 설정"""
    try:
        api_key = st.secrets["openai"]["api_key"]
        os.environ["OPENAI_API_KEY"] = api_key
    except:
        pass  # 로컬에서는 .env에서 로드됨


# 에이전트 import (지연 로딩)
@st.cache_resource
def get_agents():
    """에이전트 인스턴스 (캐싱)"""
    setup_openai()
    db = get_db()

    from src.agents.orchestrator import OrchestratorAgent
    from src.agents.ingestion import IngestionAgent
    from src.agents.claim import ClaimAgent
    from src.agents.verify import VerifyAgent
    from src.agents.collaboration import CollaborationGraphAgent

    return {
        "orchestrator": OrchestratorAgent(db),
        "ingestion": IngestionAgent(db),
        "claim": ClaimAgent(db),
        "verify": VerifyAgent(db),
        "collaboration": CollaborationGraphAgent(db),
    }


# 기본 데이터 경로
DEFAULT_DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "mock_data.xlsx")

st.set_page_config(
    page_title="Nexus HR",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 2rem;
        color: white;
    }
    .main-header h1 { margin: 0; font-size: 2.2rem; font-weight: 700; }
    .main-header p { margin: 0.5rem 0 0 0; opacity: 0.9; font-size: 1rem; }
    .member-card {
        background: linear-gradient(to right, #f8f9fa, #ffffff);
        padding: 1.5rem; border-radius: 12px; margin: 1rem 0;
        border: 1px solid #e9ecef; box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }
    .skill-tag {
        display: inline-block;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white; padding: 0.3rem 0.8rem; border-radius: 20px;
        font-size: 0.85rem; margin: 0.2rem;
    }
    .collab-badge {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        color: white; padding: 0.5rem 1rem; border-radius: 8px;
        font-size: 0.9rem; display: inline-block;
    }
    .section-header { border-bottom: 2px solid #667eea; padding-bottom: 0.5rem; margin-bottom: 1.5rem; }
    .stButton > button { border-radius: 8px; font-weight: 500; }
</style>
""", unsafe_allow_html=True)

# 메인 헤더
st.markdown("""
<div class="main-header">
    <h1>🔮 Nexus HR</h1>
    <p>멀티 에이전트 기반 증거 중심 인재 매칭 시스템</p>
</div>
""", unsafe_allow_html=True)

# Session State 초기화
if "excel_path" not in st.session_state:
    st.session_state.excel_path = DEFAULT_DATA_PATH

# DB 연결
db = get_db()

# Sidebar
with st.sidebar:
    st.markdown("## 🧭 메뉴")

    menu = st.radio(
        "메뉴 선택",
        [
            "🎯 팀 추천",
            "🔍 인재 검색",
            "───────────",
            "📋 업무 활동",
            "🏷️ 스킬 현황",
            "───────────",
            "👥 직원/데이터 관리",
            "🤖 AI 분석 실행",
        ],
        label_visibility="collapsed",
        key="main_menu",
        format_func=lambda x: x if "───" not in x else "─" * 15,
    )

    if "───" in menu:
        menu = "🎯 팀 추천"

    st.markdown("---")
    st.markdown("### 💡 상태")
    col1, col2 = st.columns(2)
    with col1:
        try:
            db.table("person").select("person_id").limit(1).execute()
            st.success("🟢 DB")
        except:
            st.error("🔴 DB")
    with col2:
        excel_exists = Path(st.session_state.excel_path).exists()
        if excel_exists:
            st.success("📁 데이터")
        else:
            st.warning("📁 없음")

    st.markdown("---")
    st.image("https://img.shields.io/badge/Nexus_HR-v0.3-667eea?style=for-the-badge", width=140)
    st.caption("Streamlit Cloud Edition")


def render_skill_tags(skills: list) -> str:
    tags = "".join([f'<span class="skill-tag">{s}</span>' for s in skills])
    return f'<div style="margin: 0.5rem 0;">{tags}</div>'


def run_async(coro):
    """비동기 함수 실행 헬퍼"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# ============ 팀 추천 ============
if menu == "🎯 팀 추천":
    st.markdown('<h2 class="section-header">🎯 프로젝트 팀 추천</h2>', unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])
    with col1:
        st.markdown("#### 📝 프로젝트 요구사항")
        project_description = st.text_area(
            "프로젝트 설명",
            placeholder="예: 실시간 결제 시스템 개발. Kafka 기반 메시지 처리와 Redis 캐싱이 필요합니다.",
            height=120,
            label_visibility="collapsed",
        )

    with col2:
        st.markdown("#### ⚙️ 설정")
        team_size = st.slider("필요 인원", min_value=1, max_value=10, value=3)
        prefer_collaboration = st.toggle("협업 이력 우선", value=True)

    st.markdown("#### 🏷️ 필요 스킬 (선택사항)")
    required_skills = st.multiselect(
        "스킬 선택",
        options=[
            "python", "java", "typescript", "react", "fastapi", "django",
            "spring", "kafka", "redis", "postgresql", "docker", "kubernetes",
            "aws", "gcp", "ml_ops", "llm_integration", "payment",
            "concurrency", "distributed_system", "security"
        ],
        label_visibility="collapsed",
    )

    st.markdown("")

    if st.button("🚀 AI 팀 추천 받기", type="primary", use_container_width=True):
        if not project_description:
            st.warning("⚠️ 프로젝트 요구사항을 입력해주세요.")
        else:
            with st.spinner("🤖 AI 에이전트가 최적의 팀을 구성하고 있습니다..."):
                from src.schemas import RecommendationRequest

                agents = get_agents()
                request = RecommendationRequest(
                    project_description=project_description,
                    required_skills=required_skills,
                    team_size=team_size,
                    prefer_collaboration=prefer_collaboration,
                )
                result = run_async(agents["orchestrator"].run_recommendation_pipeline(request))

            if result and result.teams:
                st.success("✅ 추천 완료!")

                if result.processing_note:
                    with st.expander("📋 AI 분석 노트", expanded=False):
                        st.info(result.processing_note)

                for i, team in enumerate(result.teams, 1):
                    st.markdown(f"### 🏆 추천 팀 {i}")

                    metric_cols = st.columns(4)
                    with metric_cols[0]:
                        st.metric("팀 점수", f"{team.team_score:.2f}")
                    with metric_cols[1]:
                        st.metric("팀원 수", len(team.members))
                    with metric_cols[2]:
                        total_evidence = sum(len(m.evidences or []) for m in team.members)
                        st.metric("총 근거", f"{total_evidence}개")
                    with metric_cols[3]:
                        if team.collaboration_note:
                            st.metric("협업 이력", "✅ 있음")
                        else:
                            st.metric("협업 이력", "➖")

                    if team.collaboration_note:
                        st.markdown(f'<div class="collab-badge">🤝 {team.collaboration_note}</div>', unsafe_allow_html=True)

                    st.markdown("")

                    for member in team.members:
                        st.markdown(f"""
                        <div class="member-card">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <h3 style="margin: 0; color: #333;">👤 {member.display_name}</h3>
                                    <p style="margin: 0.3rem 0; color: #666;">{member.role_title or '-'}</p>
                                </div>
                                <div style="text-align: right;">
                                    <div style="font-size: 1.8rem; font-weight: bold; color: #667eea;">{member.match_score:.0%}</div>
                                    <div style="color: #888; font-size: 0.85rem;">적합도</div>
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                        col1, col2 = st.columns([1, 1])
                        with col1:
                            st.markdown("**🏷️ 매칭 스킬**")
                            st.markdown(render_skill_tags(member.matched_skills), unsafe_allow_html=True)
                            st.markdown(f"**💬 추천 이유**")
                            st.caption(member.reasoning)

                        with col2:
                            st.markdown("**📎 근거 자료**")
                            evidences = member.evidences or []
                            if evidences:
                                for ev in evidences[:3]:
                                    strength_icon = "🟢" if ev.strength == 'direct' else "🟡"
                                    title = (ev.title or '-')[:45]
                                    if ev.url:
                                        st.markdown(f"{strength_icon} [{title}...]({ev.url})")
                                    else:
                                        st.markdown(f"{strength_icon} {title}...")
                                if len(evidences) > 3:
                                    st.caption(f"외 {len(evidences) - 3}개 더...")
                            else:
                                st.caption("근거 자료 없음")

                        st.markdown("---")
            else:
                st.warning("⚠️ 매칭되는 인재가 없습니다.")


# ============ 인재 검색 ============
elif menu == "🔍 인재 검색":
    st.markdown('<h2 class="section-header">🔍 인재 검색</h2>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🏷️ 스킬로 검색", "📋 전체 인재 목록"])

    with tab1:
        col1, col2 = st.columns([3, 1])
        with col1:
            skill_search = st.text_input("스킬 검색", placeholder="예: kafka, redis, payment", label_visibility="collapsed")
        with col2:
            search_btn = st.button("🔍 검색", use_container_width=True)

        if skill_search or search_btn:
            with st.spinner("검색 중..."):
                skill_key = skill_search.lower().replace(" ", "_")
                claims = db.table("skill_claim").select(
                    "confidence, person:person_id(person_id, display_name, role_title)"
                ).ilike("skill_key", f"%{skill_key}%").in_(
                    "status", ["verified", "downgraded"]
                ).limit(20).execute()

            if claims.data:
                st.markdown(f"### 🎯 '{skill_search}' 스킬 보유자 ({len(claims.data)}명)")
                for claim in claims.data:
                    person = claim.get("person", {})
                    confidence = claim.get("confidence", 0)
                    conf_color = "#28a745" if confidence >= 0.7 else "#ffc107" if confidence >= 0.4 else "#dc3545"

                    st.markdown(f"""
                    <div style="background: white; padding: 1rem; border-radius: 8px; margin: 0.5rem 0; border-left: 4px solid {conf_color}; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <strong style="font-size: 1.1rem;">{person.get('display_name', '-')}</strong>
                                <span style="color: #666; margin-left: 0.5rem;">{person.get('role_title', '')}</span>
                            </div>
                            <div style="background: {conf_color}; color: white; padding: 0.3rem 0.8rem; border-radius: 20px; font-weight: bold;">
                                {confidence:.0%}
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("🔍 검색 결과가 없습니다.")

    with tab2:
        with st.spinner("인재 목록 로딩 중..."):
            persons = db.table("person").select("*").eq("is_active", True).limit(500).execute()

        if persons.data:
            st.info(f"📊 총 {len(persons.data)}명의 인재가 등록되어 있습니다.")
            search_name = st.text_input("이름 검색", placeholder="이름으로 필터링...")

            for person in persons.data:
                if search_name and search_name.lower() not in person['display_name'].lower():
                    continue

                # 스킬 조회
                skills = db.table("skill_claim").select("skill_key, skill_label").eq(
                    "person_id", person["person_id"]
                ).in_("status", ["verified", "downgraded"]).limit(10).execute()

                with st.expander(f"👤 {person['display_name']} | {person.get('role_title', '-')} | {person.get('org_unit', '-')}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown(f"**📧 이메일**: {person.get('email', '-')}")
                        st.markdown(f"**🏢 조직**: {person.get('org_unit', '-')}")
                    with col2:
                        st.markdown(f"**💼 직책**: {person.get('role_title', '-')}")
                        st.markdown(f"**🏷️ 스킬 수**: {len(skills.data)}개")

                    if skills.data:
                        st.markdown(render_skill_tags([s.get("skill_label") or s["skill_key"] for s in skills.data]), unsafe_allow_html=True)
        else:
            st.warning("등록된 인재가 없습니다.")


# ============ 업무 활동 ============
elif menu == "📋 업무 활동":
    st.markdown('<h2 class="section-header">📋 업무 활동</h2>', unsafe_allow_html=True)
    st.caption("GitHub PR, Jira 이슈 등 직원들의 실제 업무 기록을 확인합니다.")

    tab1, tab2 = st.tabs(["👤 직원별 활동 조회", "📁 전체 업무 기록"])

    with tab1:
        persons = db.table("person").select("*").eq("is_active", True).limit(500).execute()

        if persons.data:
            person_options = {f"{p['display_name']} ({p.get('org_unit', '-')})": p for p in persons.data}
            selected = st.selectbox("👤 직원 선택", options=list(person_options.keys()))

            if selected:
                person = person_options[selected]
                person_id = person["person_id"]

                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 1.5rem; border-radius: 12px; color: white; margin: 1rem 0;">
                    <h2 style="margin: 0;">{person['display_name']}</h2>
                    <p style="margin: 0.5rem 0; opacity: 0.9;">
                        📧 {person.get('email', '-')} | 🏢 {person.get('org_unit', '-')} | 💼 {person.get('role_title', '-')}
                    </p>
                </div>
                """, unsafe_allow_html=True)

                # Artifact 조회
                edges = db.table("edge_person_artifact").select(
                    "edge_type, artifact:artifact_id(artifact_id, title, url, source, artifact_type)"
                ).eq("person_id", person_id).limit(100).execute()

                col1, col2 = st.columns(2)
                with col1:
                    st.metric("📁 Artifact 수", len(edges.data))

                st.markdown("### 📁 Artifact (PR, Jira 이슈)")
                if edges.data:
                    for e in edges.data:
                        artifact = e.get("artifact", {})
                        role_emoji = "✍️" if e.get("edge_type") == "authored" else "👀"
                        source_emoji = "🐙" if artifact.get("source") == "github" else "📋"
                        title = (artifact.get("title") or "-")[:60]
                        url = artifact.get("url")

                        if url:
                            st.markdown(f"{source_emoji} {role_emoji} [{title}]({url})")
                        else:
                            st.markdown(f"{source_emoji} {role_emoji} {title}")
                else:
                    st.info("Artifact가 없습니다.")

    with tab2:
        col1, col2 = st.columns(2)
        with col1:
            source_filter = st.selectbox("소스", ["전체", "github", "jira"])
        with col2:
            type_filter = st.selectbox("타입", ["전체", "pr", "issue"])

        query = db.table("artifact").select("*")
        if source_filter != "전체":
            query = query.eq("source", source_filter)
        if type_filter != "전체":
            query = query.eq("artifact_type", type_filter)

        artifacts = query.limit(100).execute()

        if artifacts.data:
            st.info(f"📊 총 {len(artifacts.data)}개")
            for a in artifacts.data:
                source_emoji = "🐙" if a.get("source") == "github" else "📋"
                title = (a.get("title") or "-")[:70]
                url = a.get("url")
                key = a.get("key", "-")

                if url:
                    st.markdown(f"{source_emoji} **[{key}]** [{title}]({url})")
                else:
                    st.markdown(f"{source_emoji} **[{key}]** {title}")


# ============ 스킬 현황 ============
elif menu == "🏷️ 스킬 현황":
    st.markdown('<h2 class="section-header">🏷️ 스킬 현황</h2>', unsafe_allow_html=True)
    st.caption("AI가 분석한 직원별 스킬 정보를 확인합니다.")

    tab1, tab2 = st.tabs(["📋 스킬 목록", "🔄 상태 일괄 변경"])

    with tab1:
        col1, col2, col3 = st.columns(3)
        with col1:
            status_filter = st.selectbox("상태", ["전체", "hypothesis", "verified", "downgraded", "rejected"])
        with col2:
            skill_filter = st.text_input("스킬 키", placeholder="python...")
        with col3:
            limit = st.number_input("조회 수", min_value=10, max_value=500, value=100)

        query = db.table("skill_claim").select(
            "*, person:person_id(display_name, email)"
        )
        if status_filter != "전체":
            query = query.eq("status", status_filter)
        if skill_filter:
            query = query.ilike("skill_key", f"%{skill_filter.lower().strip()}%")

        claims = query.limit(limit).execute()

        if claims.data:
            stat_cols = st.columns(5)
            statuses = {"hypothesis": "🔵", "verified": "✅", "downgraded": "⚠️", "rejected": "❌"}

            with stat_cols[0]:
                st.metric("전체", len(claims.data))
            for i, (status, emoji) in enumerate(statuses.items(), 1):
                count = len([c for c in claims.data if c.get("status") == status])
                with stat_cols[i]:
                    st.metric(f"{emoji} {status}", count)

            st.markdown("---")

            for claim in claims.data:
                status = claim.get("status", "-")
                status_emoji = statuses.get(status, "❓")
                confidence = claim.get("confidence", 0)
                skill_label = claim.get("skill_label") or claim.get("skill_key", "-")
                person = claim.get("person", {})
                person_name = person.get("display_name", "-") if person else "-"
                claim_id = claim.get("claim_id")

                with st.expander(f"{status_emoji} **{skill_label}** - {person_name} ({confidence:.0%})"):
                    st.markdown(f"**Claim ID**: `{claim_id}`")
                    st.markdown(f"**Person**: {person_name}")
                    st.markdown(f"**스킬**: {skill_label} (`{claim.get('skill_key', '-')}`)")
                    if claim.get("verifier_note"):
                        st.info(f"📝 {claim.get('verifier_note')}")

                    # 단건 검증 버튼
                    col1, col2 = st.columns([1, 3])
                    with col1:
                        if st.button("🔍 AI 검증", key=f"verify_{claim_id}"):
                            agents = get_agents()
                            with st.spinner("검증 중..."):
                                result = run_async(agents["verify"].verify_single(str(claim_id)))
                            st.success("검증 완료!")
                            st.json(result)
                            st.rerun()

    with tab2:
        st.markdown("#### 🔄 Claim 상태 일괄 변경")

        col1, col2 = st.columns(2)
        with col1:
            from_status = st.selectbox("변경 전", ["rejected", "downgraded", "verified", "hypothesis"])
        with col2:
            to_status = st.selectbox("변경 후", ["hypothesis", "verified", "downgraded", "rejected"])

        if st.button("🔄 일괄 변경", type="primary"):
            with st.spinner("변경 중..."):
                result = db.table("skill_claim").update(
                    {"status": to_status}
                ).eq("status", from_status).execute()
            st.success(f"✅ 변경 완료!")


# ============ 직원/데이터 관리 ============
elif menu == "👥 직원/데이터 관리":
    st.markdown('<h2 class="section-header">👥 직원/데이터 관리</h2>', unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📋 직원 목록", "➕ 직원 등록", "📊 데이터 현황"])

    with tab1:
        if st.button("🔄 새로고침"):
            st.rerun()

        persons = db.table("person").select("*").limit(200).execute()

        if persons.data:
            st.success(f"📊 총 {len(persons.data)}명")

            for person in persons.data:
                status = "🟢" if person.get('is_active') else "🔴"
                with st.expander(f"{status} {person['display_name']} | {person.get('role_title', '-')}"):
                    st.markdown(f"**📧 이메일**: {person.get('email', '-')}")
                    st.markdown(f"**🏢 조직**: {person.get('org_unit', '-')}")
                    st.markdown(f"**💼 직책**: {person.get('role_title', '-')}")

                    if st.button("🗑️ 삭제", key=f"del_{person['person_id']}"):
                        db.table("person").delete().eq("person_id", person["person_id"]).execute()
                        st.rerun()

    with tab2:
        with st.form("person_form"):
            col1, col2 = st.columns(2)
            with col1:
                display_name = st.text_input("이름 *")
                email = st.text_input("이메일 *")
                org_unit = st.text_input("조직/팀")
            with col2:
                role_title = st.text_input("직책")
                is_active = st.checkbox("활성 상태", value=True)

            if st.form_submit_button("➕ 등록", type="primary"):
                if display_name and email:
                    db.table("person").insert({
                        "display_name": display_name,
                        "email": email,
                        "org_unit": org_unit or None,
                        "role_title": role_title or None,
                        "is_active": is_active,
                    }).execute()
                    st.success(f"✅ '{display_name}' 등록 완료!")

    with tab3:
        st.markdown("### 📊 데이터베이스 현황")

        col1, col2, col3 = st.columns(3)

        persons_count = len(db.table("person").select("person_id").limit(1000).execute().data)
        artifacts_count = len(db.table("artifact").select("artifact_id").limit(1000).execute().data)
        claims_count = len(db.table("skill_claim").select("claim_id").limit(1000).execute().data)

        with col1:
            st.metric("👥 직원 수", persons_count)
        with col2:
            st.metric("📁 업무 기록", artifacts_count)
        with col3:
            st.metric("🏷️ 스킬 분석", claims_count)


# ============ AI 분석 실행 ============
elif menu == "🤖 AI 분석 실행":
    st.markdown('<h2 class="section-header">🤖 AI 분석 실행</h2>', unsafe_allow_html=True)
    st.caption("GitHub/Jira 데이터를 AI가 분석하여 스킬과 협업 관계를 추출합니다.")

    st.markdown("### 📁 데이터 소스")
    excel_path = st.text_input("Excel 파일 경로", value=st.session_state.excel_path)
    st.session_state.excel_path = excel_path

    if Path(excel_path).exists():
        st.success("✅ 파일 준비됨")
    else:
        st.error("❌ 파일 없음")

    st.markdown("---")
    st.markdown("### 🤖 에이전트 실행")
    st.caption("순서대로 실행하세요: Ingestion → Claim → Verify → Collaboration")

    agent_cols = st.columns(4)

    agent_list = [
        ("1️⃣ Ingestion", "데이터 수집", "ingestion", True),
        ("2️⃣ Claim", "스킬 가설 생성", "claim", False),
        ("3️⃣ Verify", "가설 검증", "verify", False),
        ("4️⃣ Collaboration", "협업 분석", "collaboration", False),
    ]

    for i, (name, desc, agent_key, needs_excel) in enumerate(agent_list):
        with agent_cols[i]:
            st.markdown(f"**{name}**")
            st.caption(desc)

            if st.button("▶️ 실행", key=f"run_{i}", use_container_width=True):
                if needs_excel and not Path(st.session_state.excel_path).exists():
                    st.error("Excel 파일 필요!")
                else:
                    agents = get_agents()
                    with st.spinner("실행 중..."):
                        if agent_key == "ingestion":
                            result = run_async(agents["ingestion"].run(st.session_state.excel_path))
                        else:
                            result = run_async(agents[agent_key].run())

                    st.success("완료!")
                    st.json(result)
