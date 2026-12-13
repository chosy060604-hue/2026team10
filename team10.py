# [필수 설치 패키지 안내 - 터미널에 아래 명령어를 복사·붙여넣기 하여 실행하세요]
# pip install streamlit pandas numpy requests beautifulsoup4 kiwipiepy wordcloud matplotlib plotly lxml
# [실행 방법]
# streamlit run team10.py

import os
import re
import json
import html
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from email.utils import parsedate_to_datetime
import pandas as pd
import requests
from bs4 import BeautifulSoup
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from kiwipiepy import Kiwi

# 페이지 기본 설정
st.set_page_config(
    page_title="연도별 신조어·유행어 세대 갈등 및 사회 인식 분석",
    layout="wide",
    initial_sidebar_state="expanded"
)


# 다크/라이트 모드 모두에서 가독성을 보장하는 인라인 스타일 박스 출력 함수 (CSS class 미사용)
def render_box(content_html, bg="#F8FAFC", border="#CBD5E1", left="#2563EB"):
    box_style = (
        f"background-color:{bg};border:1px solid {border};border-left:5px solid {left};"
        "border-radius:8px;padding:15px 18px;margin-bottom:12px;color:#1E293B;line-height:1.6;"
    )
    st.markdown(f"<div style='{box_style}'>{content_html}</div>", unsafe_allow_html=True)


# 2000~2026 연도별 실제 유행 시점 고증을 거친 대표 신조어·유행어 3선 데이터베이스
SLANG_DB = {
    2000: [
        {"word": "엽기", "meaning": "기괴하고 기발하며 기존 상식을 깨는 행동이나 현상", "background": "엽기토끼(마시마로) 플래시 애니메이션과 인터넷 소설 열풍으로 N세대 B급 문화 확산", "category": "문화·유머"},
        {"word": "강추", "meaning": "강력 추천의 줄임말", "background": "PC통신에서 인터넷 게시판으로 넘어오던 시기 두 글자 축약어 대유행", "category": "일상·소통"},
        {"word": "당근이지", "meaning": "당연하지를 발음이 비슷한 당근으로 익살스럽게 바꾼 표현", "background": "초기 인터넷 채팅과 시트콤을 통해 확산된 대표적 언어유희", "category": "일상·소통"},
    ],
    2001: [
        {"word": "작업", "meaning": "이성에게 호감을 얻기 위해 의도적으로 접근하는 행위", "background": "청년층 연애 풍속도의 변화와 영화·예능을 통해 일상어로 정착", "category": "연애·트렌드"},
        {"word": "원츄", "meaning": "원한다(Want you)를 소리 나는 대로 적은 최고 추천·호감 표현", "background": "초기 온라인 커뮤니티와 음악·게임 게시판 중심의 통신언어 확산", "category": "일상·소통"},
        {"word": "즐", "meaning": "즐거운 시간 보내라는 인사말에서 상대를 무시·차단하는 말로 변형된 은어", "background": "온라인 채팅·게임방에서 세대 간 통신언어 의미 변이를 보여준 대표 사례", "category": "세대·소통"},
    ],
    2002: [
        {"word": "붉은악마", "meaning": "대한민국 축구 국가대표팀 응원단 및 거리 응원 열풍", "background": "2002 한일 월드컵 4강 신화와 세대 통합적 광장 응원 문화 형성", "category": "사회·문화"},
        {"word": "대박", "meaning": "일이 매우 크게 성공하거나 놀라운 상황을 뜻하는 감탄사", "background": "상업적 흥행을 넘어 전 세대가 사용하는 일상 긍정 감탄사로 정착", "category": "일상·소통"},
        {"word": "비호감", "meaning": "호감이 가지 않거나 불쾌감을 주는 대상", "background": "인터넷 포털 댓글 문화 활성화와 함께 대중의 호불호 표현이 직설화됨", "category": "감정·반응"},
    ],
    2003: [
        {"word": "얼짱", "meaning": "얼굴이 매우 잘생기거나 예쁜 사람을 일컫는 말", "background": "하두리 웹캠과 인터넷 얼짱 카페 열풍으로 2003년 최고 신조어로 선정", "category": "외모·트렌드"},
        {"word": "몸짱", "meaning": "운동을 통해 탄탄하고 건강하게 가꾼 몸매를 가진 사람", "background": "자기관리와 피트니스 트렌드 급부상", "category": "외모·트렌드"},
        {"word": "폐인", "meaning": "특정 드라마나 커뮤니티에 밤새 몰입하는 열성 마니아층", "background": "2003년 드라마 다모(다모 폐인)와 디시인사이드 폐인 문화 결집", "category": "팬덤·문화"},
    ],
    2004: [
        {"word": "웰빙", "meaning": "육체적·정신적 건강의 조화를 통해 행복한 삶을 추구하는 태도", "background": "2004년 주5일 근무제 본격 시행과 함께 삶의 질에 대한 관심 급증", "category": "라이프스타일"},
        {"word": "싸이질", "meaning": "싸이월드 미니홈피를 꾸미고 사진과 글을 올리며 소통하는 행위", "background": "도토리·미니룸 중심의 국내 초기 SNS 전성기와 디지털 자아 표현", "category": "IT·소통"},
        {"word": "일촌", "meaning": "싸이월드에서 맺는 친밀한 온라인 인맥 관계", "background": "오프라인 인간관계가 온라인 인맥 지도로 재편되던 소셜 네트워크 문화", "category": "IT·소통"},
    ],
    2005: [
        {"word": "간지", "meaning": "멋이나 스타일, 세련된 분위기를 뜻하는 은어", "background": "패션 커뮤니티와 1020 세대 문화에서 시작해 대중적 유행어로 확산", "category": "외모·트렌드"},
        {"word": "완소", "meaning": "완전 소중한의 줄임말로 매우 아끼는 대상이나 인물을 지칭", "background": "미니홈피와 블로그 중심의 1020 세대 감성 축약어 유행", "category": "일상·소통"},
        {"word": "안습", "meaning": "안구에 습기 찬다의 줄임말로 눈물 날 만큼 딱하고 슬픈 상황", "background": "예능과 온라인 커뮤니티에서 슬픈 상황을 유머로 넘기는 자조적 표현", "category": "감정·반응"},
    ],
    2006: [
        {"word": "훈남", "meaning": "외모가 조각 같지 않아도 분위기와 인성이 훈훈해 호감을 주는 남성", "background": "극단적 얼짱 문화에 대한 반작용으로 부드러운 호감형 이미지 선호", "category": "외모·트렌드"},
        {"word": "쌩얼", "meaning": "화장을 하지 않은 맨얼굴", "background": "연예인 민낯 공개 유행과 자연스러운 아름다움을 강조하는 트렌드", "category": "외모·트렌드"},
        {"word": "지름신", "meaning": "충동구매를 부추기는 가상의 신이 강림했다는 뜻의 유머 표현", "background": "인터넷 쇼핑몰 급성장과 신용카드·온라인 소비 심리의 희화화", "category": "소비·경제"},
    ],
    2007: [
        {"word": "88만원세대", "meaning": "비정규직과 저임금 고용 불안에 내몰린 20대 청년층", "background": "2007년 동명의 저서 출간 직후 한국 사회 세대 불평등 담론의 시초가 됨", "category": "세대·경제"},
        {"word": "볼매", "meaning": "볼수록 매력 있는 사람의 줄임말", "background": "첫인상보다 개성과 매력을 중시하는 청년층 줄임말 문화", "category": "연애·트렌드"},
        {"word": "쩌리", "meaning": "중심에 끼지 못하고 겉도는 주변인이나 비중이 적은 사람", "background": "무한도전 등 리얼 버라이어티 예능을 통해 대중화된 자조 섞인 유행어", "category": "문화·유머"},
    ],
    2008: [
        {"word": "엄친아", "meaning": "엄마 친구 아들, 모든 면이 완벽해 부모의 비교 대상이 되는 인물", "background": "2008년 초 인기 웹툰에서 유래해 입시·취업 비교 문화에 지친 청년층 공감 획득", "category": "세대·갈등"},
        {"word": "베프", "meaning": "베스트 프렌드(가장 친한 친구)의 줄임말", "background": "휴대폰 문자와 메신저 보급 속 1020 세대 관계 축약어 정착", "category": "일상·소통"},
        {"word": "근자감", "meaning": "근거 없는 자신감의 줄임말", "background": "온라인 토론과 예능 프로그램에서 허세를 꼬집는 신조어로 유행", "category": "감정·반응"},
    ],
    2009: [
        {"word": "엣지", "meaning": "개성 있고 날카롭게 세련된 패션이나 일 처리 포인트", "background": "2009년 드라마 스타일의 대사 엣지 있게가 전 연령대 유행어로 확산", "category": "외모·트렌드"},
        {"word": "품절남", "meaning": "결혼이나 연애로 더 이상 다른 이성에게 기회가 없는 매력적인 남성", "background": "유명 스타들의 결혼 발표와 홈쇼핑 용어가 결합된 미디어 신조어", "category": "연애·트렌드"},
        {"word": "빵꾸똥꾸", "meaning": "시트콤 지붕뚫고 하이킥에서 유행한 불만 섞인 감탄 표현", "background": "2009년 방영 시트콤 대사의 유행과 방통위 권고 조치를 둘러싼 세대 시각차", "category": "문화·유머"},
    ],
    2010: [
        {"word": "차도남", "meaning": "차가운 도시 남자의 줄임말", "background": "세련되고 개인주의적인 도시 전문직 캐릭터가 대중문화 이상형으로 부상", "category": "연애·트렌드"},
        {"word": "잉여", "meaning": "사회에서 쓰임 없이 남는 존재라고 청년층이 스스로를 낮춰 부른 말", "background": "청년 취업난 장기화 속 잉여인간 담론과 자기비하적 유머 결합", "category": "세대·경제"},
        {"word": "스마트족", "meaning": "스마트폰을 능숙하게 활용해 일상과 정보를 관리하는 계층", "background": "아이폰 국내 보급 본격화와 함께 모바일 전환 및 세대 디지털 격차 시작", "category": "IT·세대"},
    ],
    2011: [
        {"word": "삼포세대", "meaning": "경제적 압박으로 연애·결혼·출산 세 가지를 포기한 청년 세대", "background": "2011년 언론 기획보도로 촉발되어 주거비·학자금·취업난 세대 담론 상징화", "category": "세대·갈등"},
        {"word": "멘붕", "meaning": "멘탈 붕괴의 줄임말로 큰 충격이나 정신적 혼란 상태", "background": "SNS와 웹툰을 통해 급속히 퍼지며 경쟁 사회 스트레스를 대변한 유행어", "category": "감정·반응"},
        {"word": "불금", "meaning": "불타는 금요일의 줄임말", "background": "주5일 수업·근무 완전 정착과 맞물린 금요일 밤 여가 소비 트렌드", "category": "라이프스타일"},
    ],
    2012: [
        {"word": "힐링", "meaning": "지친 몸과 마음을 치유하고 정서적 위로를 얻는 활동", "background": "힐링캠프 방영과 위로 에세이 열풍 등 경쟁 피로 사회의 치유 갈망 반영", "category": "라이프스타일"},
        {"word": "돌직구", "meaning": "에둘러 말하지 않고 정면으로 솔직하고 강하게 던지는 발언", "background": "야구 용어에서 파생되어 권위적 화법을 거부하는 직설적 소통 방식으로 유행", "category": "일상·소통"},
        {"word": "흔남", "meaning": "길에서 흔히 볼 수 있는 평범한 남자(또는 흔녀)", "background": "훈남·얼짱 등 과도한 외모 기준에 대비되는 평범한 다수의 일상적 자칭", "category": "일상·소통"},
    ],
    2013: [
        {"word": "갑질", "meaning": "권력이나 지위의 우위(갑)를 이용해 약자(을)에게 부당한 횡포를 부리는 행위", "background": "2013년 남양유업 사태 등을 계기로 기업·직장 내 불공정 권력 구조 공분 폭발", "category": "사회·갈등"},
        {"word": "먹방", "meaning": "음식을 맛있게 먹는 모습을 보여주는 방송 콘텐츠", "background": "영화 황해 하정우 밈과 인터넷 개인방송이 결합하며 글로벌 신조어로 성장", "category": "문화·미디어"},
        {"word": "케미", "meaning": "사람 사이의 조화나 궁합(Chemistry)이 잘 맞는 상태", "background": "드라마·예능 출연진 간 호흡뿐 아니라 직장·일상 인간관계 핵심 표현으로 정착", "category": "일상·소통"},
    ],
    2014: [
        {"word": "썸", "meaning": "연애 시작 전 서로 호감을 주고받으며 탐색하는 미묘한 관계", "background": "2014년 히트곡 썸(Some) 열풍과 정식 연애 비용·감정 소모를 부담스러워하는 청년 심리", "category": "연애·트렌드"},
        {"word": "금수저", "meaning": "부모의 막대한 재력과 지위를 물려받아 출발선이 다른 특권층", "background": "계층 이동 사다리 붕괴와 부의 대물림에 대한 청년층 박탈감 공론화", "category": "사회·갈등"},
        {"word": "의리", "meaning": "사람 사이에 마땅히 지켜야 할 도리를 과장되게 외치던 유행어(으리)", "background": "배우 김보성의 으리 밈이 광고·온라인 패러디로 확산되며 유머 소비", "category": "문화·유머"},
    ],
    2015: [
        {"word": "헬조선", "meaning": "지옥과 조선의 합성어로 한국 사회의 극심한 불평등과 경쟁을 비판한 말", "background": "2015년 청년 실업 악화와 수저계급론 확산 속 사회 구조에 대한 냉소 최고조", "category": "사회·갈등"},
        {"word": "흙수저", "meaning": "부모의 경제적 지원 없이 자수성가하기 어려운 서민층 청년", "background": "부모 자산 규모로 자녀 계급을 나누는 수저계급론의 핵심 갈등 키워드", "category": "사회·갈등"},
        {"word": "뇌섹남", "meaning": "뇌가 섹시한 남자, 지적인 매력과 주관을 갖춘 인물", "background": "2015년 예능 문제적 남자 방영과 함께 지적 역량을 중시하는 매력 기준 부상", "category": "외모·트렌드"},
    ],
    2016: [
        {"word": "혼술", "meaning": "남과 어울리지 않고 혼자 술이나 밥(혼밥)을 즐기는 생활 방식", "background": "2016년 드라마 혼술남녀 방영 및 1인 가구 증가에 따른 개인주의 여가 정착", "category": "라이프스타일"},
        {"word": "아재개그", "meaning": "중년 남성(아재)들이 주로 구사하는 말장난 위주의 유머", "background": "기성세대의 유머 코드를 청년층이 재해석하며 세대 간 문화 차이를 부각", "category": "세대·소통"},
        {"word": "팩트폭력", "meaning": "반박하기 힘든 객관적 사실로 상대의 정곡을 찌르는 말", "background": "감정적 훈계나 위선을 거부하고 냉정한 사실을 선호하는 온라인 소통 방식", "category": "일상·소통"},
    ],
    2017: [
        {"word": "욜로", "meaning": "인생은 한 번뿐(YOLO), 불확실한 미래보다 현재의 행복을 위해 소비하는 태도", "background": "저성장과 내 집 마련 포기로 현재의 여행·경험 소비에 집중하는 청년 세태", "category": "소비·경제"},
        {"word": "급식체", "meaning": "초·중·고교생들이 즐겨 쓰는 독특한 변형 어미(오지고요 등)와 은어", "background": "10대 유튜브·SNS 문화 확산과 기성세대와의 언어 장벽 심화", "category": "세대·소통"},
        {"word": "스튜핏", "meaning": "어리석은 과소비를 꾸짖는 유행어(반대말 그뤠잇)", "background": "2017년 김생민의 영수증 열풍으로 욜로에 맞선 짠테크·절약 열풍 동시 부상", "category": "소비·경제"},
    ],
    2018: [
        {"word": "소확행", "meaning": "일상에서 느낄 수 있는 작지만 확실한 행복", "background": "2018년 대표 트렌드 키워드로 거창한 성공 대신 소소한 일상 만족 추구", "category": "라이프스타일"},
        {"word": "워라밸", "meaning": "일과 개인 삶의 균형(Work and Life Balance)", "background": "2018년 주 52시간 근무제 시행과 기성세대의 장시간 야근 문화 거부", "category": "노동·세대"},
        {"word": "갑분싸", "meaning": "갑자기 분위기 싸해진다의 줄임말", "background": "눈치 없는 발언으로 대화 흐름이 끊기는 상황을 짚는 1020 대표 축약어", "category": "일상·소통"},
    ],
    2019: [
        {"word": "라떼는말이야", "meaning": "나 때는 말이야를 비꼰 말로 과거 경험을 강요하는 기성세대를 풍자", "background": "직장 내 수직적 위계와 꼰대 문화에 대한 MZ세대의 유머러스한 저항", "category": "세대·갈등"},
        {"word": "플렉스", "meaning": "자신의 성공이나 부를 당당히 과시하며 고가품을 소비하는 행위", "background": "2019년 힙합 경연과 유튜브를 통해 확산된 자기표현형 과시 소비", "category": "소비·경제"},
        {"word": "꾸안꾸", "meaning": "꾸민 듯 안 꾸민 듯 자연스러우면서도 세련된 스타일", "background": "과도한 치장보다 자연스러운 자기다움을 중시하는 밀레니얼 패션·일상 코드", "category": "라이프스타일"},
    ],
    2020: [
        {"word": "영끌", "meaning": "영혼까지 끌어모아 대출을 받아 부동산·주식에 투자하는 행위", "background": "2020년 집값 급등기 근로소득만으로는 계층 상승이 불가능하다는 청년 불안 반영", "category": "사회·갈등"},
        {"word": "동학개미", "meaning": "코로나 폭락장에서 외국인 매도세에 맞서 국내 주식을 대거 사들인 개인 투자자", "background": "초저금리 유동성과 2030 세대의 주식·자산 시장 대거 유입", "category": "소비·경제"},
        {"word": "집콕", "meaning": "외출을 자제하고 집 안에 머무르며 여가와 재택근무를 해결하는 생활", "background": "2020년 코로나19 팬데믹과 사회적 거리두기로 인한 비대면 일상화", "category": "사회·문화"},
    ],
    2021: [
        {"word": "갓생", "meaning": "신(God)과 인생의 합성어로 작은 목표를 세워 성실하고 규칙적으로 사는 삶", "background": "팬데믹 장기화 속 통제 가능한 일상 루틴으로 자존감을 지키는 MZ세대 문화", "category": "라이프스타일"},
        {"word": "무야호", "meaning": "무한도전 과거 출연자 장면이 재발굴되며 크게 신날 때 쓰는 밈", "background": "2021년 상반기 유튜브 알고리즘 역주행으로 전 세대에 퍼진 대표 인터넷 밈", "category": "문화·유머"},
        {"word": "머선129", "meaning": "무슨 일이고의 사투리 발음을 숫자와 결합해 놀라움을 뜻하는 표현", "background": "예능과 스트리머 방송을 통해 확산된 소리 나는 대로 적는 유희적 조어", "category": "일상·소통"},
    ],
    2022: [
        {"word": "중꺾마", "meaning": "중요한 것은 꺾이지 않는 마음의 줄임말", "background": "2022 롤드컵 데프트 인터뷰와 카타르 월드컵 16강 진출을 상징하는 국민 응원어", "category": "감정·반응"},
        {"word": "어쩔티비", "meaning": "어쩌라고 가서 TV나 봐라는 뜻의 상대방 말 받아치기 유행어", "background": "잘파세대(10대) 특유의 무맥락 말장난 유행과 기성세대와의 화법 격차", "category": "세대·소통"},
        {"word": "오운완", "meaning": "오늘 운동 완료의 줄임말로 일상 운동을 SNS에 인증하는 문화", "background": "2022년 바디프로필·헬스 열풍과 함께 정점을 찍은 자기관리 인증 키워드", "category": "라이프스타일"},
    ],
    2023: [
        {"word": "오히려좋아", "meaning": "불리하거나 당황스러운 상황에서도 긍정적 측면을 찾아내는 태도", "background": "경기 침체와 불확실성을 유머와 긍정적 전환으로 넘기는 청년층 심리", "category": "감정·반응"},
        {"word": "맑눈광", "meaning": "맑은 눈의 광인, 해맑은 표정으로 기성 위계에 굴하지 않고 할 말을 하는 캐릭터", "background": "SNL 코리아 MZ오피스 코너를 통해 직장 내 세대 갈등을 풍자한 핵심 키워드", "category": "세대·갈등"},
        {"word": "폼미쳤다", "meaning": "기량이나 상태(Form)가 놀라울 정도로 뛰어나다는 찬사", "background": "스포츠 중계와 유튜브 밈에서 시작해 일상 최고의 칭찬 표현으로 확산", "category": "일상·소통"},
    ],
    2024: [
        {"word": "럭키비키", "meaning": "초긍정적 사고방식(원영적 사고)으로 모든 우연을 행운으로 재해석하는 밈", "background": "2024년 고물가·취업난 속 현실 압박을 초긍정 유머로 승화하는 심리 방어기제", "category": "감정·반응"},
        {"word": "추구미", "meaning": "추구하다와 아름다울 미(美)의 합성어로 자신이 지향하는 개성·이미지", "background": "타인의 시선이나 유행보다 개인 고유의 취향과 정체성을 중시하는 Z세대 특성", "category": "라이프스타일"},
        {"word": "텍스트힙", "meaning": "독서와 필사 등 텍스트를 읽고 기록하는 행위를 멋지고 힙하게 여기는 현상", "background": "2024년 도서전 열풍과 한강 노벨문학상 수상으로 폭발한 1020 독서 문화", "category": "문화·트렌드"},
    ],
    2025: [
        {"word": "느좋", "meaning": "느낌 좋다의 줄임말로 세련되고 감각적인 대상이나 분위기를 칭찬하는 말", "background": "긴 설명 대신 직관적인 두 글자 감상 공유를 선호하는 잘파세대 소통어", "category": "일상·소통"},
        {"word": "칠가이", "meaning": "어떤 스트레스 상황에서도 동요하지 않고 평정심과 여유를 유지하는 태도", "background": "글로벌 Chill Guy 밈 유입과 감정 소모를 줄이려는 청년층 태도 결합", "category": "감정·반응"},
        {"word": "아보하", "meaning": "아주 보통의 하루, 과시적 행복보다 무탈하고 평온한 일상을 지향하는 태도", "background": "2025년 SNS 행복 과시 피로감에서 벗어나 평범한 일상을 지키려는 가치관", "category": "라이프스타일"},
    ],
    2026: [
        {"word": "도파민디톡스", "meaning": "숏폼·SNS 등 즉각적 디지털 자극을 의도적으로 줄이고 집중력을 회복하려는 실천", "background": "알고리즘 중독과 과잉 자극 피로감에 대응해 전 세대로 확산된 디지털 절제 생활 문화", "category": "라이프스타일"},
        {"word": "저속노화", "meaning": "식단·수면·혈당 관리로 신체 노화 속도를 늦추며 장기적 건강을 챙기는 삶", "background": "자극적 식습관과 스트레스에 대한 반작용으로 2030 세대까지 일상화된 건강 루틴", "category": "라이프스타일"},
        {"word": "무해력", "meaning": "자극과 갈등이 없는 순수하고 귀여운 대상에서 정서적 위안을 얻는 힘", "background": "극단적 사회 갈등과 혐오 피로감 속에서 무해한 콘텐츠를 찾는 대중 심리", "category": "감정·반응"},
    ],
}

# 기사성 상투어·언론사명·일반 명사 제거용 불용어 사전
STOPWORDS = {
    "방송", "올해", "발언", "배우", "기자", "뉴스", "기사", "언론", "보도", "사진", "영상",
    "사람", "생각", "때문", "정도", "요즘", "최근", "이번", "오늘", "어제", "내일", "시간",
    "우리", "자신", "모습", "이야기", "문제", "상황", "경우", "부분", "내용", "결과", "이유",
    "시작", "사용", "표현", "단어", "신조어", "유행어", "의미", "세대", "한국", "사회", "문화",
    "온라인", "커뮤니티", "댓글", "네티즌", "누리꾼", "대중", "국민", "시민", "관련", "대한",
    "통해", "위해", "대해", "가장", "정말", "진짜", "너무", "매우", "아주", "조금", "많이",
    "하나", "가지", "이상", "이하", "사이", "중심", "기준", "대상", "진행", "공개", "출연",
    "프로그램", "예능", "드라마", "영화", "가수", "아이돌", "연예인", "스타", "감독", "작가",
    "인터뷰", "화제", "논란", "이슈", "관심", "반응", "분위기", "트렌드", "현상", "변화",
    "시대", "과거", "현재", "미래", "연도", "작년", "내년", "지금", "당시", "이후", "이전",
    "네이버", "블로그", "카페", "유튜브", "제공", "무단", "전재", "배포", "금지", "연합뉴스", "뉴시스"
}

POSITIVE_WORDS = {
    "행복", "위로", "치유", "긍정", "희망", "응원", "성취", "균형", "만족", "자유", "공감",
    "소통", "발전", "혁신", "건강", "활력", "즐거움", "웃음", "유쾌", "존중", "성장", "성실",
    "평온", "행운", "기쁨", "환영", "지지", "호평", "매력", "실용", "효율", "인기", "열풍", "힐링"
}

NEGATIVE_WORDS = {
    "갈등", "혐오", "비하", "차별", "불평등", "박탈감", "불안", "피로", "스트레스", "분노",
    "횡포", "갑질", "실업", "포기", "붕괴", "양극화", "단절", "고립", "중독", "저하", "압박",
    "비판", "지적", "우려", "위기", "고통", "자조", "냉소", "격차", "부담", "상실", "좌절", "소외"
}

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"}


# 형태소 분석기 인스턴스 캐싱 로드
@st.cache_resource
def get_kiwi():
    return Kiwi()


# 로컬 및 리눅스 배포 서버(packages.txt fonts-nanum) 한글 폰트 경로 탐색
def get_korean_font_path():
    local_font = os.path.join(os.path.dirname(os.path.abspath(__file__)), "NanumGothic.ttf")
    if os.path.exists(local_font):
        return local_font
    candidates = [
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf",
        "C:/Windows/Fonts/malgun.ttf",
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


# HTML 태그 제거 및 문자열 공백 정제
def clean_text(raw):
    if not raw:
        return ""
    text = BeautifulSoup(html.unescape(raw), "html.parser").get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


# Streamlit Secrets 또는 환경변수에서 네이버 Open API 키 자동 로드
def load_naver_keys():
    cid, csec = "", ""
    try:
        cid = st.secrets.get("NAVER_CLIENT_ID", "")
        csec = st.secrets.get("NAVER_CLIENT_SECRET", "")
    except Exception:
        pass
    return cid or os.environ.get("NAVER_CLIENT_ID", ""), csec or os.environ.get("NAVER_CLIENT_SECRET", "")


# 네이버 검색 Open API 호출 (NAVER API HUB 공식 경로 /search/v1/{endpoint} 우선 시도 후 구버전 폴백)
def fetch_naver_openapi(cid, csec, endpoint, query, display=25):
    if not cid or not csec:
        return []
    cid, csec = cid.strip(), csec.strip()
    targets = [
        (
            f"https://naverapihub.apigw.ntruss.com/search/v1/{endpoint}",
            {"X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": csec},
            {"query": query, "display": display, "sort": "sim", "format": "json"},
        ),
        (
            f"https://openapi.naver.com/v1/search/{endpoint}.json",
            {"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": csec},
            {"query": query, "display": display, "sort": "sim"},
        ),
    ]
    for url, headers, params in targets:
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=7)
            if resp.status_code == 200:
                items = []
                for it in resp.json().get("items", []):
                    items.append({
                        "title": clean_text(it.get("title", "")),
                        "snippet": clean_text(it.get("description", "")),
                        "pubDate": it.get("pubDate", "") or it.get("postdate", ""),
                        "source": it.get("cafename") or it.get("bloggername") or "네이버 뉴스",
                    })
                return items
        except Exception:
            continue
    return []


# 구글 뉴스 RSS 수집 (연도 기간 필터 적용, 뉴스 보조 수집원)
def fetch_news_rss(keyword, year, limit=20):
    q = f'"{keyword}" after:{year}-01-01 before:{year + 1}-01-01'
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}&hl=ko&gl=KR&ceid=KR:ko"
    items = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=7)
        if resp.status_code == 200:
            root = ET.fromstring(resp.content)
            for item in root.findall(".//item")[:limit]:
                raw_title = clean_text(item.findtext("title", ""))
                press_match = re.search(r"\s+-\s+([^-]+)$", raw_title)
                press = press_match.group(1).strip() if press_match else "언론보도"
                title = re.sub(r"\s+-\s+[^-]+$", "", raw_title).strip()
                items.append({
                    "title": title,
                    "snippet": "",
                    "pubDate": item.findtext("pubDate", ""),
                    "source": press
                })
    except Exception:
        pass
    return items


# 뉴스 기사(네이버 API + 구글 RSS) 및 온라인 반응(네이버 API 키 존재 시에만 카페·블로그 수집) 통합 함수
@st.cache_data(ttl=1800, show_spinner=False)
def collect_articles_and_community(keyword, year, cid="", csec=""):
    news, comm = [], []

    # 1. 네이버 API 키가 있을 때만 공식 뉴스 + 카페글 + 블로그 온라인 여론 수집
    if cid and csec:
        news.extend(fetch_naver_openapi(cid, csec, "news", f'"{keyword}" {year}', 25))
        if len(news) < 6:
            news.extend(fetch_naver_openapi(cid, csec, "news", f"{keyword} 세대", 15))
        for c in fetch_naver_openapi(cid, csec, "cafearticle", f'"{keyword}" {year}', 20):
            c["source"] = f"네이버 카페({c['source']})"
            comm.append(c)
        for b in fetch_naver_openapi(cid, csec, "blog", f'"{keyword}" {year} 공감 반응', 15):
            b["source"] = f"네이버 블로그({b['source']})"
            comm.append(b)

    # 2. 뉴스 보조 수집 (API 키 유무와 관계없이 실제 언론 헤드라인 확보)
    rss_news = fetch_news_rss(keyword, year, 20)
    if len(rss_news) < 4:
        q2 = urllib.parse.quote(f'"{keyword}" {year}년')
        try:
            r2 = requests.get(f"https://news.google.com/rss/search?q={q2}&hl=ko&gl=KR&ceid=KR:ko", headers=HEADERS, timeout=7)
            if r2.status_code == 200:
                for item in ET.fromstring(r2.content).findall(".//item")[:15]:
                    t = re.sub(r"\s+-\s+[^-]+$", "", clean_text(item.findtext("title", ""))).strip()
                    rss_news.append({"title": t, "snippet": "", "pubDate": item.findtext("pubDate", ""), "source": "언론보도"})
        except Exception:
            pass
    news.extend(rss_news)

    # 3. 뉴스-온라인 반응 중복 원문 제거
    dedup_news, seen_n = [], set()
    for it in news:
        if it["title"] and it["title"] not in seen_n:
            seen_n.add(it["title"])
            dedup_news.append(it)

    dedup_comm, seen_c = [], set()
    for it in comm:
        if it["title"] and it["title"] not in seen_c and it["title"] not in seen_n:
            seen_c.add(it["title"])
            dedup_comm.append(it)

    return dedup_news, dedup_comm


# 네이버 데이터랩 실측 조회(NAVER API HUB 공식 경로 /search-trend/v1/search 우선 시도) 및 2016년 이전 문서 빈도 집계
@st.cache_data(ttl=1800, show_spinner=False)
def fetch_trend_data(keyword, year, articles, comments, cid="", csec=""):
    today = datetime.now()
    max_month = today.month if year >= today.year else 12
    months = [f"{year}-{m:02d}" for m in range(1, max_month + 1)]

    # 1. 네이버 데이터랩 Open API 실측 (2016년 이후 공식 지원)
    if cid and csec and year >= 2016:
        cid, csec = cid.strip(), csec.strip()
        start_date = f"{year}-01-01"
        end_date = today.strftime("%Y-%m-%d") if year >= today.year else f"{year}-12-31"
        age_groups = {"청년층(10~20대)": ["2", "3", "4"], "중장년층(40~50대)": ["7", "8", "9", "10"]}
        targets = [
            (
                "https://naverapihub.apigw.ntruss.com/search-trend/v1/search",
                {
                    "X-NCP-APIGW-API-KEY-ID": cid,
                    "X-NCP-APIGW-API-KEY": csec,
                    "Content-Type": "application/json",
                },
            ),
            (
                "https://openapi.naver.com/v1/datalab/search",
                {
                    "X-Naver-Client-Id": cid,
                    "X-Naver-Client-Secret": csec,
                    "Content-Type": "application/json",
                },
            ),
        ]

        for url, headers in targets:
            results = {}
            ok = True
            for label, ages in age_groups.items():
                body = {
                    "startDate": start_date,
                    "endDate": end_date,
                    "timeUnit": "month",
                    "keywordGroups": [{"groupName": keyword, "keywords": [keyword]}],
                    "ages": ages,
                }
                try:
                    res = requests.post(url, headers=headers, data=json.dumps(body), timeout=7)
                    if res.status_code == 200:
                        pts = res.json().get("results", [{}])[0].get("data", [])
                        results[label] = {p["period"][:7]: round(float(p["ratio"]), 1) for p in pts}
                    else:
                        ok = False
                        break
                except Exception:
                    ok = False
                    break

            if ok and len(results) == 2 and (results["청년층(10~20대)"] or results["중장년층(40~50대)"]):
                return pd.DataFrame({
                    "월": months,
                    "청년층(10~20대)": [results["청년층(10~20대)"].get(m, 0.0) for m in months],
                    "중장년층(40~50대)": [results["중장년층(40~50대)"].get(m, 0.0) for m in months],
                    "데이터출처": f"네이버 데이터랩 Open API 실측 ({start_date} ~ {end_date})",
                })

    # 2. 2016년 이전 연도 또는 API 키 미입력 시: 실제 수집 문서의 월별 발행량 집계
    youth_terms = {"10대", "20대", "청년", "대학생", "취준", "알바", "MZ", "젠지", "인스타", "유튜브", "밈"}
    older_terms = {"40대", "50대", "중장년", "중년", "기성세대", "직장", "부모", "가정", "은퇴"}
    y_cnt, o_cnt = Counter(), Counter()

    for doc in articles + comments:
        pub = str(doc.get("pubDate", ""))
        m_idx = None
        try:
            dt = parsedate_to_datetime(pub)
            if dt.year == year:
                m_idx = dt.month
        except Exception:
            m_match = re.match(r"^(\d{4})(\d{2})(\d{2})$", pub)
            if m_match and int(m_match.group(1)) == year:
                m_idx = int(m_match.group(2))
        if not m_idx or m_idx > max_month:
            continue

        txt = f"{doc['title']} {doc['snippet']}"
        y_cnt[m_idx] += sum(1 for w in youth_terms if w in txt) + (1 if doc in comments else 0)
        o_cnt[m_idx] += sum(1 for w in older_terms if w in txt) + (1 if doc in articles else 0)

    peak = max(list(y_cnt.values()) + list(o_cnt.values()) + [1])
    src_msg = (
        "2016년 이전 구간(데이터랩 미지원): 실제 수집 문서 월별 언급 빈도 집계"
        if (cid and csec and year < 2016)
        else "수집 문서 월별 언급 빈도 실집계 (네이버 API 키 설정 시 데이터랩 실측 전환)"
    )
    return pd.DataFrame({
        "월": months,
        "청년층(10~20대)": [round(y_cnt[idx] / peak * 100, 1) for idx in range(1, max_month + 1)],
        "중장년층(40~50대)": [round(o_cnt[idx] / peak * 100, 1) for idx in range(1, max_month + 1)],
        "데이터출처": src_msg,
    })


# Kiwi 형태소 분석 기반 핵심 명사 추출 및 실제 수집 텍스트 기반 감성 비율 계산
def analyze_morphemes_and_sentiment(articles, comments):
    kiwi = get_kiwi()
    docs = [f"{x['title']} {x['snippet']}" for x in articles + comments if x.get("title")]
    noun_counts = Counter()

    for text in docs:
        for tok in kiwi.tokenize(text):
            if tok.tag in ("NNG", "NNP") and 2 <= len(tok.form) <= 6:
                w = tok.form.strip()
                if w not in STOPWORDS and not w.isdigit():
                    noun_counts[w] += 1

    if not docs:
        return dict(noun_counts), {"긍정": 0.0, "중립": 100.0, "부정(갈등·불안)": 0.0}

    pos_docs, neu_docs, neg_docs = 0, 0, 0
    for text in docs:
        p_hit = sum(1 for w in POSITIVE_WORDS if w in text)
        n_hit = sum(1 for w in NEGATIVE_WORDS if w in text)
        if n_hit > p_hit:
            neg_docs += 1
        elif p_hit > n_hit:
            pos_docs += 1
        else:
            neu_docs += 1

    total = len(docs)
    ratios = {
        "긍정": round(pos_docs / total * 100, 1),
        "중립": round(neu_docs / total * 100, 1),
        "부정(갈등·불안)": round(neg_docs / total * 100, 1),
    }
    return dict(noun_counts), ratios


# 워드클라우드 생성 (해당 연도 대표 신조어 3선 중심 + 실제 수집된 갈등·맥락 명사 결합, 타 연도 신조어 배제)
def build_wordcloud(year, selected_word, noun_counts, other_year):
    own_words = [item["word"] for item in SLANG_DB.get(year, [])]
    other_words = {item["word"] for item in SLANG_DB.get(other_year, [])} - {selected_word}
    freq = {}

    for idx, w in enumerate(own_words):
        freq[w] = (50 if w == selected_word else 25 - idx * 4) + noun_counts.get(w, 0) * 5

    for w, cnt in sorted(noun_counts.items(), key=lambda x: x[1], reverse=True):
        if w not in freq and w not in other_words and str(year) not in w and cnt >= 2:
            freq[w] = cnt * 3
        if len(freq) >= 28:
            break

    wc = WordCloud(
        font_path=get_korean_font_path(),
        width=650,
        height=380,
        background_color="#FFFFFF",
        colormap="Blues" if year % 2 == 0 else "Oranges",
        prefer_horizontal=0.9,
        max_words=28,
        random_state=year
    ).generate_from_frequencies(freq or {selected_word: 10})
    return wc


# -------------------- 사이드바: 분석 조건 입력 --------------------
def_id, def_sec = load_naver_keys()
years_list = list(range(2000, 2027))

with st.sidebar:
    st.subheader("분석 조건 및 API 설정")
    c_y1, c_y2 = st.columns(2)
    with c_y1:
        year1 = st.selectbox("기준 연도 1", years_list, index=None, placeholder="연도 선택")
    with c_y2:
        year2 = st.selectbox("비교 연도 2", years_list, index=None, placeholder="연도 선택")

    if year1 is not None:
        kw1 = st.selectbox(f"{year1}년 대표 신조어 (3선)", [x["word"] for x in SLANG_DB[year1]], index=None, placeholder="신조어 선택")
    else:
        kw1 = st.selectbox("기준 연도 1 대표 신조어", [], index=None, placeholder="먼저 연도를 선택하세요", disabled=True)

    if year2 is not None:
        kw2 = st.selectbox(f"{year2}년 대표 신조어 (3선)", [x["word"] for x in SLANG_DB[year2]], index=None, placeholder="신조어 선택")
    else:
        kw2 = st.selectbox("비교 연도 2 대표 신조어", [], index=None, placeholder="먼저 연도를 선택하세요", disabled=True)

    st.markdown("---")
    gen_groups = st.multiselect(
        "세대 비교 그룹 선택",
        options=["청년층(10~20대)", "중장년층(40~50대)"],
        default=["청년층(10~20대)", "중장년층(40~50대)"]
    ) or ["청년층(10~20대)", "중장년층(40~50대)"]

    with st.expander("네이버 Open API 키 설정", expanded=not bool(def_id and def_sec)):
        naver_id = st.text_input("Client ID", value=def_id, type="password")
        naver_secret = st.text_input("Client Secret", value=def_sec, type="password")

    run_btn = st.button("실시간 비교 분석 실행", type="primary", use_container_width=True)

# -------------------- 메인 상단 헤더 및 상태 관리 --------------------
st.title("연도별 대표 신조어 기반 세대 갈등 및 사회 인식 변화 분석")

if run_btn:
    if year1 is None or year2 is None or not kw1 or not kw2:
        st.warning("왼쪽 사이드바에서 기준 연도 1·2와 각 연도의 대표 신조어를 모두 선택한 뒤 실행해 주세요.")
    else:
        st.session_state["params"] = (year1, year2, kw1, kw2, tuple(gen_groups), naver_id.strip(), naver_secret.strip())

if "params" not in st.session_state:
    render_box(
        "<strong>[분석 시작 안내]</strong><br>"
        "1. 왼쪽 사이드바에서 비교할 <strong>기준 연도 1</strong>과 <strong>비교 연도 2</strong>를 선택해 주세요.<br>"
        "2. 각 연도에 해당하는 <strong>대표 신조어</strong>를 선택한 뒤 <strong>[실시간 비교 분석 실행]</strong> 버튼을 누르면 분석 결과가 표시됩니다.",
        bg="#F8FAFC", border="#CBD5E1", left="#2563EB"
    )
    st.stop()

y1, y2, k1, k2, active_gens, cid, csec = st.session_state["params"]
has_naver_key = bool(cid and csec)

with st.spinner(f"{y1}년('{k1}') vs {y2}년('{k2}') 데이터 수집 및 형태소 분석 중..."):
    art_1, comm_1 = collect_articles_and_community(k1, y1, cid, csec)
    art_2, comm_2 = collect_articles_and_community(k2, y2, cid, csec)

    df_t1 = fetch_trend_data(k1, y1, art_1, comm_1, cid, csec)
    df_t2 = fetch_trend_data(k2, y2, art_2, comm_2, cid, csec)

    nouns_1, sent_1 = analyze_morphemes_and_sentiment(art_1, comm_1)
    nouns_2, sent_2 = analyze_morphemes_and_sentiment(art_2, comm_2)

# 상단 핵심 지표 요약
gap_1 = round(df_t1["청년층(10~20대)"].mean() - df_t1["중장년층(40~50대)"].mean(), 1)
gap_2 = round(df_t2["청년층(10~20대)"].mean() - df_t2["중장년층(40~50대)"].mean(), 1)

k_col1, k_col2, k_col3, k_col4 = st.columns(4)
k_col1.metric(f"기준 연도 1 ({y1}년)", k1, f"부정·갈등 {sent_1['부정(갈등·불안)']}%")
k_col2.metric(f"비교 연도 2 ({y2}년)", k2, f"부정·갈등 {sent_2['부정(갈등·불안)']}%")
k_col3.metric(f"{y1}년 청년-중장년 격차", f"{gap_1:+.1f} pt", f"수집 문서 {len(art_1) + len(comm_1)}건")
k_col4.metric(f"{y2}년 청년-중장년 격차", f"{gap_2:+.1f} pt", f"수집 문서 {len(art_2) + len(comm_2)}건")

# -------------------- 메인 3개 탭 영역 --------------------
tab1, tab2, tab3 = st.tabs([
    "탭 1. 연도별 신조어 & 여론 원문",
    "탭 2. 세대별 검색 관심도 추이",
    "탭 3. 갈등 키워드 시각화 & 종합 리포트"
])

# [탭 1] 대표 신조어 뜻풀이·배경 요약 및 실제 수집된 뉴스·온라인 반응 비교
with tab1:
    meta_1 = next((x for x in SLANG_DB[y1] if x["word"] == k1), SLANG_DB[y1][0])
    meta_2 = next((x for x in SLANG_DB[y2] if x["word"] == k2), SLANG_DB[y2][0])

    col_l, col_r = st.columns(2)
    for col, yr, meta, arts, comms, bar_color, bg_color in [
        (col_l, y1, meta_1, art_1, comm_1, "#2563EB", "#F8FAFC"),
        (col_r, y2, meta_2, art_2, comm_2, "#D97706", "#FFFBEB")
    ]:
        with col:
            top3_names = ", ".join([x["word"] for x in SLANG_DB[yr]])
            render_box(
                f"<strong>[{yr}년 대표 신조어 3선]</strong> {top3_names}<br>"
                f"<strong>[선택 신조어]</strong> {meta['word']} ({meta['category']})<br>"
                f"<strong>[뜻풀이]</strong> {meta['meaning']}<br>"
                f"<strong>[등장 배경]</strong> {meta['background']}",
                bg=bg_color, left=bar_color
            )

            st.markdown(f"**[{yr}년 · '{meta['word']}'] 언론 기사 헤드라인 ({len(arts)}건 수집)**")
            if arts:
                for a in arts[:4]:
                    snip = f"<br><span style='font-size:0.86rem;color:#475569;'>{a['snippet'][:100]}...</span>" if a["snippet"] else ""
                    render_box(f"<strong>[{a['source']}]</strong> {a['title']}{snip}", bg="#FFFFFF", left="#64748B")
            else:
                render_box("해당 조건의 언론 기사가 수집되지 않았습니다.", bg="#FFFFFF", left="#94A3B8")

            st.markdown(f"**[{yr}년 · '{meta['word']}'] 온라인 카페·블로그 반응 ({len(comms)}건 수집)**")
            if not has_naver_key:
                render_box(
                    "온라인 반응(네이버 카페·블로그) 수집은 네이버 Open API 키가 설정된 경우에만 활성화됩니다. "
                    "사이드바 또는 Streamlit Secrets에 API 키를 등록해 주세요.",
                    bg="#F1F5F9", left="#94A3B8"
                )
            elif comms:
                for c in comms[:4]:
                    snip = f"<br><span style='font-size:0.86rem;color:#475569;'>{c['snippet'][:100]}...</span>" if c["snippet"] else ""
                    render_box(f"<strong>[{c['source']}]</strong> {c['title']}{snip}", bg="#F1F5F9", left=bar_color)
            else:
                render_box("해당 연도·키워드 조건으로 검색된 네이버 카페·블로그 게시글이 없습니다.", bg="#F1F5F9", left="#94A3B8")

# [탭 2] 세대별 검색 관심도 시계열 비교 그래프 및 정량 요약표
with tab2:
    st.subheader(f"세대별 검색 관심도 격차 및 유행 주기 ({y1}년 '{k1}' vs {y2}년 '{k2}')")
    tc1, tc2 = st.columns(2)

    for col, yr, kw, df_t, main_color in [
        (tc1, y1, k1, df_t1, "#2563EB"),
        (tc2, y2, k2, df_t2, "#D97706")
    ]:
        with col:
            st.caption(f"출처: {df_t['데이터출처'].iloc[0]}")
            fig = go.Figure()
            if "청년층(10~20대)" in active_gens:
                fig.add_trace(go.Scatter(x=df_t["월"], y=df_t["청년층(10~20대)"], mode="lines+markers", name="청년층(10~20대)", line=dict(color=main_color, width=3)))
            if "중장년층(40~50대)" in active_gens:
                fig.add_trace(go.Scatter(x=df_t["월"], y=df_t["중장년층(40~50대)"], mode="lines+markers", name="중장년층(40~50대)", line=dict(color="#64748B", width=2.5, dash="dash")))
            fig.update_layout(
                title=f"[{yr}년] '{kw}' 월별 관심도 추이",
                xaxis_title="월", yaxis_title="상대 관심 지수 (0~100)",
                yaxis=dict(range=[0, 108]), hovermode="x unified", height=370, template="plotly_white"
            )
            st.plotly_chart(fig, use_container_width=True)

    peak_1 = df_t1.loc[df_t1["청년층(10~20대)"].idxmax(), "월"] if df_t1["청년층(10~20대)"].max() > 0 else "-"
    peak_2 = df_t2.loc[df_t2["청년층(10~20대)"].idxmax(), "월"] if df_t2["청년층(10~20대)"].max() > 0 else "-"
    summary_df = pd.DataFrame([
        {"구분": f"기준 연도 1 ({y1}년)", "대표 신조어": k1, "청년층 정점 월": peak_1, "청년층 평균": round(df_t1["청년층(10~20대)"].mean(), 1), "중장년층 평균": round(df_t1["중장년층(40~50대)"].mean(), 1), "청년-중장년 격차": f"{gap_1:+.1f} pt"},
        {"구분": f"비교 연도 2 ({y2}년)", "대표 신조어": k2, "청년층 정점 월": peak_2, "청년층 평균": round(df_t2["청년층(10~20대)"].mean(), 1), "중장년층 평균": round(df_t2["중장년층(40~50대)"].mean(), 1), "청년-중장년 격차": f"{gap_2:+.1f} pt"},
    ])
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

# [탭 3] 워드클라우드, 여론 감성 비율 막대그래프, 종합 비교 리포트
with tab3:
    st.subheader(f"연도별 신조어 및 갈등 맥락 키워드 워드클라우드 ({y1}년 vs {y2}년)")
    wc_l, wc_r = st.columns(2)
    with wc_l:
        st.markdown(f"**[{y1}년 '{k1}' 중심 키워드]**")
        fig_w1, ax_w1 = plt.subplots(figsize=(6.5, 3.8))
        ax_w1.imshow(build_wordcloud(y1, k1, nouns_1, y2), interpolation="bilinear")
        ax_w1.axis("off")
        st.pyplot(fig_w1, use_container_width=True)
        plt.close(fig_w1)

    with wc_r:
        st.markdown(f"**[{y2}년 '{k2}' 중심 키워드]**")
        fig_w2, ax_w2 = plt.subplots(figsize=(6.5, 3.8))
        ax_w2.imshow(build_wordcloud(y2, k2, nouns_2, y1), interpolation="bilinear")
        ax_w2.axis("off")
        st.pyplot(fig_w2, use_container_width=True)
        plt.close(fig_w2)

    st.markdown("---")
    st.subheader("실제 수집 여론 기반 감성 및 갈등 논조 비율 비교")
    sent_df = pd.DataFrame([
        {"연도·키워드": f"{y1}년 '{k1}'", "감성 분류": "긍정", "비율(%)": sent_1["긍정"]},
        {"연도·키워드": f"{y1}년 '{k1}'", "감성 분류": "중립", "비율(%)": sent_1["중립"]},
        {"연도·키워드": f"{y1}년 '{k1}'", "감성 분류": "부정(갈등·불안)", "비율(%)": sent_1["부정(갈등·불안)"]},
        {"연도·키워드": f"{y2}년 '{k2}'", "감성 분류": "긍정", "비율(%)": sent_2["긍정"]},
        {"연도·키워드": f"{y2}년 '{k2}'", "감성 분류": "중립", "비율(%)": sent_2["중립"]},
        {"연도·키워드": f"{y2}년 '{k2}'", "감성 분류": "부정(갈등·불안)", "비율(%)": sent_2["부정(갈등·불안)"]},
    ])
    fig_s = px.bar(
        sent_df, x="연도·키워드", y="비율(%)", color="감성 분류", barmode="group", text="비율(%)",
        color_discrete_map={"긍정": "#10B981", "중립": "#64748B", "부정(갈등·불안)": "#EF4444"}, height=360
    )
    fig_s.update_traces(texttemplate="%{text}%", textposition="outside")
    fig_s.update_layout(yaxis=dict(range=[0, 108]), template="plotly_white")
    st.plotly_chart(fig_s, use_container_width=True)

    neg_diff = round(sent_2["부정(갈등·불안)"] - sent_1["부정(갈등·불안)"], 1)
    top_n1 = ", ".join([w for w, _ in sorted(nouns_1.items(), key=lambda x: x[1], reverse=True)[:5]]) or k1
    top_n2 = ", ".join([w for w, _ in sorted(nouns_2.items(), key=lambda x: x[1], reverse=True)[:5]]) or k2
    tone_desc = (
        f"부정·갈등 비율이 {abs(neg_diff)}%p 상승하여 사회 구조적 불안이나 세대 갈등 논조가 더 강하게 포착됩니다."
        if neg_diff > 0 else
        f"부정·갈등 비율이 {abs(neg_diff)}%p 낮아지고 일상 공감·유희·자기관리 중심의 소비가 두드러집니다."
        if neg_diff < 0 else
        "두 시기 모두 유사한 수준의 감성 분포를 보입니다."
    )

    render_box(
        f"<strong>[{y1}년 vs {y2}년 사회 변화 및 세대 인식 종합 리포트]</strong><br>"
        f"1. <strong>분석 표본:</strong> {y1}년('{k1}') 뉴스 {len(art_1)}건·온라인 반응 {len(comm_1)}건 / "
        f"{y2}년('{k2}') 뉴스 {len(art_2)}건·온라인 반응 {len(comm_2)}건의 실제 수집 텍스트를 분석했습니다.<br>"
        f"2. <strong>핵심 연관 명사 변화:</strong> {y1}년 [{top_n1}] 중심에서 {y2}년 [{top_n2}] 중심으로 여론 맥락이 이동했습니다.<br>"
        f"3. <strong>감성 및 갈등 논조:</strong> {y1}년 부정·갈등 {sent_1['부정(갈등·불안)']}% 대비 {y2}년 {sent_2['부정(갈등·불안)']}%로, {tone_desc}<br>"
        f"4. <strong>세대 관심도 격차:</strong> 청년층과 중장년층의 평균 관심 지수 차이는 {y1}년 {gap_1:+.1f}pt, {y2}년 {gap_2:+.1f}pt로 집계되었습니다.",
        bg="#EFF6FF", border="#93C5FD", left="#1D4ED8"
    )
