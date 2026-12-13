# 그누빌 검색엔진

그누빌은 미리 수집한 문서를 SQLite 역색인에서 찾는 소규모 검색엔진입니다. 웹 화면에서 AND/OR 검색, BM25와 TF-IDF 비교, 자동완성, 검색어 강조, 페이지 이동과 북마크를 사용할 수 있습니다. 북마크는 현재 브라우저에만 저장됩니다.

![그누빌 검색 홈](docs/home.png)

[모바일 홈](docs/mobile.png) · [검색 결과](docs/results.png)

상단에는 [한국외국어대학교 홈페이지 로고](https://www.hufs.ac.kr/sites/hufs/images/common/logo-top-color.png)를 사용했습니다. Gnuvil 글자는 [Nunito](static/Nunito-OFL.txt)로 제작했습니다.

## GitHub Codespaces에서 실행하고 접속하기

Codespaces에서 그누빌을 실행하면 브라우저에서 검색을 테스트하고, 필요할 때 팀원에게 시연 링크를 공유할 수 있습니다.

### 1. Codespace 열기

저장소의 `main` 브랜치에서 **Code → Codespaces → Create codespace on main**을 선택합니다. 이미 만든 Codespace가 있다면 [내 Codespaces](https://github.com/codespaces)에서 다시 열 수 있습니다.

### 2. 검색 서버 실행하기

웹 VS Code에서 **Terminal → New Terminal**을 열고, `compose.yaml`이 있는 저장소 루트에서 실행합니다.

```bash
docker compose up -d --build
docker compose ps
```

`search`가 `healthy`로 표시되면 서버가 준비된 상태입니다. 기본 설정에서는 빈 DB에 예시 문서 20건이 자동으로 들어갑니다.

<details>
<summary>Docker를 사용할 수 없을 때</summary>

Python 3.12 환경에서 다음 명령으로 실행합니다.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
GNUVIL_DEMO=1 python -m uvicorn web:app --host 0.0.0.0 --port 18001
```

서버가 켜져 있는 동안 이 터미널을 유지하세요. `Ctrl+C`로 종료할 수 있습니다.

</details>

### 3. 브라우저에서 접속하기

1. VS Code 하단의 **Ports** 탭을 엽니다.
2. `18001`이 목록에 없으면 **Add Port**를 눌러 `18001`을 입력합니다. `.env`에서 `GNUVIL_PORT`를 바꿨다면 그 값을 입력합니다.
3. 해당 포트의 **Open in Browser**(지구본 아이콘)를 누르거나 전달된 주소를 복사해 엽니다. 주소는 `https://<codespace-이름>-18001.app.github.dev/` 형태입니다.
4. 검색창에 `메모리`를 입력해 결과를 확인합니다. 같은 주소 뒤에 `/docs`를 붙이면 API 문서, `/health`를 붙이면 상태와 문서 수를 볼 수 있습니다.

Codespace **내부 터미널**에서는 `curl -fsS http://127.0.0.1:18001/health`로 서버를 확인할 수 있습니다. 개인 PC의 브라우저에서는 **Ports** 탭의 전달 주소를 사용하세요.

### 4. 시연 링크 공유하기

본인만 접속할 때는 **Private**을 유지합니다. 팀원에게 시연할 때는 **Ports → 18001 우클릭 → Port Visibility → Public**을 선택한 뒤 전달 주소를 공유합니다. Public 링크는 주소를 아는 누구나 접속할 수 있습니다. 시연이 끝나면 다시 **Private**으로 바꿉니다. [GitHub 포트 전달 안내](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace)

Codespace가 중지되면 전달 주소도 접속할 수 없게 됩니다. 다시 연 뒤 `docker compose ps`로 서버 상태를 확인하고 필요하면 `docker compose up -d`를 실행하세요. 상시 운영은 [Debian 13 호스팅 안내](docs/hosting.md)를 참고하세요.

## 내 컴퓨터나 서버에서 실행하기

```sh
docker compose up -d --build
docker compose ps
```

실행한 컴퓨터에서 [검색 화면](http://127.0.0.1:18001/) 또는 [API 문서](http://127.0.0.1:18001/docs)를 엽니다. 첫 실행에는 비어 있는 DB에 직접 작성한 학습 예시 20건이 들어갑니다. 예시 제목은 관련 위키백과 자료로 연결됩니다. `메모리`나 `반도체 메모리`를 입력하고 검색 조건을 바꿔보세요. 실제 검색 범위는 이 DB에 저장된 문서입니다.

**[Debian 13 호스팅 및 데이터 관리 안내](docs/hosting.md)** 에서 포트 변경, 실제 문서 추가, 외부 공개, 업데이트와 백업을 확인하세요.

Docker 없이 실행하려면 Python 3.12 가상환경에서 다음 명령을 사용합니다. 기본 웹 실행은 예시를 자동 추가하지 않으므로 여기서는 별도로 색인합니다.

```sh
python -m pip install -r requirements.txt
python main.py index examples/starter.json
python -m uvicorn web:app --host 127.0.0.1 --port 18001
```

## 검색 흐름

1. `main.py crawl` 또는 `main.py index`가 문서를 저장하고 역색인을 갱신합니다.
2. `static/app.js`가 FastAPI(`web.py`)에 검색을 요청합니다. 웹 서비스는 수집 요청을 받지 않습니다.
3. `GET /search?q=메모리&mode=AND&rank=bm25&limit=8&offset=0`은 기존 검색 결과 필드에 처리 시간 `elapsed_ms`를 더해 반환합니다. 웹 화면 기본값은 BM25, API에서 rank 생략 시 기존 TF-IDF입니다. 잘못된 값은 400, FastAPI 매개변수 형식 오류는 422입니다.
4. BM25는 k1=1.2, b=0.75로 단어 빈도 증가의 효과를 제한하고 평균 문서 길이를 반영합니다. 두 알고리즘 모두 동점은 ID순입니다.
5. `/suggest?q=메모`는 마지막 토큰의 접두어를 완성합니다. `/topics`는 제목에 자주 쓰인 토큰을, `/health`는 DB 연결 상태와 문서 수를 제공합니다.

아래 CLI와 로컬 JSON API는 Python 3.10 이상 표준 라이브러리만으로도 사용할 수 있습니다. Docker의 DB는 별도 볼륨에 있으므로 Docker로 배포했다면 [컨테이너 안에서 수집](docs/hosting.md)하세요.

## 기존 CLI로 샘플 페이지 6개 수집하기

저장소 루트에서 터미널 두 개를 엽니다. 첫 번째 터미널에서 스터디용 HTML을 제공합니다.

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory examples/site
```

두 번째 터미널에서 목록 페이지를 수집하고 검색합니다.

```sh
python main.py crawl http://127.0.0.1:8765/index.html --output data/documents.json
python main.py search "메모리"
python main.py search "검색엔진 역색인"
python main.py search "검색엔진 메모리" --mode OR
```

수집 결과는 `indexed: 6`입니다. `메모리`의 첫 결과는 **가상 메모리**, 두 번째는 **CPU 캐시**입니다. `검색엔진 역색인`은 두 단어가 모두 있는 **검색엔진 구조** 한 건을 반환합니다. 색인은 기본적으로 `data/search.sqlite3`에 저장되므로 수집 서버를 종료한 뒤에도 검색할 수 있습니다.

다른 팀원은 내보낸 JSON을 받아 별도 DB에 같은 색인을 만들 수 있습니다. JSON은 `id`, `url`, `title`, `body`를 담은 문서 배열입니다. 가져올 때는 URL로 같은 문서를 식별하고 대상 DB의 ID를 사용합니다.

```sh
python main.py --db data/copy.sqlite3 index data/documents.json
python main.py --db data/copy.sqlite3 search "역색인"
```

## 기존 로컬 JSON API (표준 라이브러리)

두 번째 터미널에서 API를 시작합니다. API는 기본적으로 `127.0.0.1:8000`에서 실행됩니다. `--site`에는 수집할 출처를 등록하며 여러 번 지정할 수 있습니다. 검색만 할 때는 생략할 수 있습니다.

```sh
python main.py serve --site http://127.0.0.1:8765
```

| 요청 | 입력 | 응답 |
| --- | --- | --- |
| `POST /crawl` | JSON 본문의 `url`, 선택 항목 `max_pages`(기본 10, 1~100), `max_depth`(기본 2, 0~10) | 수집·색인을 마치면 처리한 문서 수 `indexed`와 실패 목록 `errors` 반환 |
| `GET /search` | 필수 `q`, 선택 항목 `mode`(기본 AND 또는 OR), `limit`(기본 10, 1~100), `offset`(기본 0) | `query`, `mode`, 전체 일치 건수 `total`, `limit`, `offset`, 결과 배열 `results` |

PowerShell에서 두 경로를 호출할 수 있습니다.

```powershell
$body = '{"url":"http://127.0.0.1:8765/index.html","max_pages":10}'
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/crawl' -ContentType 'application/json' -Body $body
$query = [uri]::EscapeDataString('메모리')
$result = Invoke-RestMethod "http://127.0.0.1:8000/search?q=$query&limit=5"
$result.results | Format-Table title, url, score
```

각 검색 결과는 `id`, `title`, `url`, 본문 미리보기 `snippet`, 관련도 `score`를 담습니다. 일치하는 문서가 없으면 HTTP 200과 빈 배열을 반환합니다. 잘못된 입력은 400, 등록하지 않은 수집 출처는 403, 다른 API 수집이 진행 중이면 409를 반환합니다. 수집 중 개별 페이지에 실패한 경우 응답의 `errors`에서 URL과 사유를 확인할 수 있습니다.

## 수집·색인·검색 방식

- **crawler**는 큐로 같은 출처(스킴·호스트·포트)의 링크를 너비 우선 탐색합니다. URL의 `#fragment`를 제거해 중복 방문을 줄이고, robots.txt의 접근 규칙과 페이지 수·깊이 제한을 적용합니다. 시작 페이지 깊이는 0입니다. HTML 응답은 페이지당 2 MiB까지 읽으며 자바스크립트를 실행하지 않습니다.
- **indexer**는 한글·영문·숫자를 토큰화하고 문서별 단어 빈도를 저장합니다. 일부 한국어 조사는 원문과 함께 조사를 뗀 형태도 색인합니다. 예를 들어 `검색엔진은`을 `검색엔진`으로 찾을 수 있습니다. 같은 URL을 재수집하면 ID를 유지하면서 본문과 역색인을 한 트랜잭션으로 교체합니다.
- **search**는 AND에서 모든 검색어가 일치하는 문서, OR에서 하나 이상 일치하는 문서를 고릅니다. 검색어마다 `(등장 횟수 / 문서 토큰 수) × (1 + ln((전체 문서 수 + 1) / (일치 문서 수 + 1)))`를 더합니다. 동점이면 문서 ID가 작은 순서로 반환합니다.

## 검증

Python 3.12 가상환경에서 웹 테스트 의존성까지 설치합니다.

```sh
python -m pip install -r requirements.txt httpx==0.28.1
python -m unittest discover -s tests -v
```

테스트는 임시 DB와 로컬 HTTP 서버를 사용합니다. 샘플 수집, 검색어·모드 조합 9개, 관련도 순서, 페이지네이션, 재색인, API 오류 응답, CLI의 JSON 내보내기와 가져오기를 검증합니다.
