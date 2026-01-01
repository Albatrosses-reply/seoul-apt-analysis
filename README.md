# 서울 아파트 저평가 분석 시스템

서울 25개 구의 아파트 실거래가 데이터를 분석하여 저평가된 아파트를 찾아주는 Streamlit 대시보드입니다.

## 주요 기능

- **데이터 수집**: 국토교통부 실거래가 API를 통해 매매/전월세 데이터 수집
- **저평가 분석**: 4가지 지표를 종합한 저평가 점수 산출
- **필터링**: 기간, 면적, 가격대별 필터링
- **시각화**: 가격 추이 차트, 등급 분포 등

## 저평가 점수 산출 기준

| 지표 | 가중치 | 설명 |
|------|--------|------|
| 단지 평균 대비 | 35% | 최근 6개월 평균가 대비 현재가 |
| 신고가 대비 | 25% | 역대 최고가 대비 하락률 |
| 전세가율 | 25% | 전세가/매매가 비율 |
| 층수 보정 | 15% | 고층인데 저가면 추가 점수 |

## 로컬 실행

### 1. 패키지 설치
```bash
pip install -r requirements.txt
```

### 2. 앱 실행
```bash
streamlit run app.py
```

## Streamlit Cloud 배포

### 1. GitHub 저장소 생성

GitHub에 새 저장소를 만들고 코드를 업로드합니다.

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

### 2. Streamlit Cloud 연결

1. [share.streamlit.io](https://share.streamlit.io) 접속
2. GitHub 계정으로 로그인
3. "New app" 클릭
4. 저장소, 브랜치, 메인 파일(`app.py`) 선택
5. "Deploy" 클릭

### 3. Secrets 설정 (중요!)

배포 후 Streamlit Cloud에서 API 키를 설정해야 합니다.

1. 앱 설정 (⋮ 메뉴) → "Settings" 클릭
2. "Secrets" 섹션에 아래 내용 입력:

```toml
[API_KEYS]
PUBLIC_DATA = "실제_공공데이터_API_키"
VWORLD = "실제_VWORLD_API_키"
```

3. "Save" 클릭 후 앱 재시작

## 프로젝트 구조

```
├── app.py              # Streamlit 메인 앱
├── config.py           # 설정 및 API 키 관리
├── api_client.py       # API 호출 함수
├── analysis.py         # 저평가 분석 로직
├── requirements.txt    # 필요 패키지
├── .gitignore          # Git 제외 파일
└── .streamlit/
    └── secrets.toml.example  # Secrets 예시
```

## API 키 발급

### 공공데이터포털 (매매/전월세 실거래가)
1. [data.go.kr](https://data.go.kr) 회원가입
2. "아파트매매 실거래 상세자료" 검색 → 활용신청
3. "아파트 전월세 실거래자료" 검색 → 활용신청
4. 승인 후 마이페이지에서 API 키 확인

### VWorld (공시가격)
1. [vworld.kr](https://www.vworld.kr) 회원가입
2. 개발자 → API 신청
3. "부동산" 카테고리에서 공시가격 API 신청

## 라이선스

이 프로젝트는 개인 학습 및 연구 목적으로 제작되었습니다.
