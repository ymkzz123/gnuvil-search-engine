# Debian 13 공용 서버에서 그누빌 운영하기

## 1. Guacamole 안의 터미널에서 준비

공용 시연 담당자 한 명이 진행합니다. 아래는 PR 병합 후 기본 브랜치를 사용하는 절차입니다.

```bash
whoami
git --version
docker version
docker compose version
ss -ltn 'sport = :18001'
mkdir -p ~/gnuvil
cd ~/gnuvil
git clone https://github.com/ymkzz123/gnuvil-search-engine.git staging
cd staging
```

이미 복제했다면 해당 폴더로 이동합니다. PR을 먼저 시연하려면 새 복제본에서 `git switch feat/gnuvil-web-search`를 실행합니다. 병합 후 `git switch main`으로 복귀합니다.

## 2. 포트와 데이터 선택

`nano .env`로 다음 값을 저장합니다. 포트가 사용 중이면 빈 포트를 고릅니다.

```dotenv
COMPOSE_PROJECT_NAME=gnuvil-staging
GNUVIL_PORT=18001
GNUVIL_DEMO=1
```

- 데모는 비어 있는 DB에서만 예시 20건을 추가합니다. 실제 문서만 운영하려면 첫 기동 전 `GNUVIL_DEMO=0`으로 설정하세요. 이미 들어간 데이터는 설정 변경으로 지워지지 않습니다.
- 데모와 실서비스를 분리하려면 별도의 복제본에서 다른 프로젝트 이름과 포트를 쓰세요. 각 프로젝트는 별도의 SQLite 볼륨을 갖습니다. 이름을 바꾸면 기존 볼륨 대신 새 볼륨이 연결됩니다.
- 공용 계정에서는 개인 실습 폴더에도 고유한 프로젝트 이름과 포트를 사용하세요. 이 구분은 권한 격리를 제공하지 않습니다.

## 3. 실행과 확인

```bash
docker compose config
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:18001/health
```

처음에는 이미지 다운로드와 빌드가 필요합니다. 서비스가 시작되면 Guacamole **내부** 브라우저에서 [검색 화면](http://127.0.0.1:18001/)을 엽니다. 포트를 바꿨다면 주소도 변경합니다. 메모리를 검색하고 결과의 제목을 누릅니다. 데모를 끈 빈 DB는 문서 수가 0으로 표시됩니다.

문제가 생기면 `docker compose logs --tail 100 search`를 확인하세요. 컨테이너는 서버의 루프백에만 포트를 연결하고, 재부팅 후 Docker 서비스가 시작되면 수동 중지하지 않은 컨테이너를 재시작하도록 설정했습니다.

## 4. 검색할 문서 추가

수집이 허용된 실제 공개 HTML 시작 주소를 입력하세요. 수집한 문서는 실행 중인 웹 검색에 바로 반영됩니다. 같은 출처만 따라가므로 최종 도착 페이지의 주소를 사용하세요.

```bash
read -r -p "시작 URL 입력 > " SEED_URL
docker compose exec -T search python main.py crawl "$SEED_URL" --max-pages 10 --max-depth 1
curl -fsS http://127.0.0.1:18001/health
```

`indexed`는 신규 및 재처리한 건수입니다. `errors`와 전체 문서 수를 함께 확인하세요. 같은 URL을 다시 수집하면 기존 내용을 교체합니다. 원문 삭제는 자동 동기화되지 않습니다. 주기적 갱신은 기본적으로 꺼져 있습니다. 사이트 이용 조건과 robots.txt를 확인하고 수집 작업을 한 번에 하나씩 실행하세요.

직접 만든 JSON은 [예시 파일](../examples/starter.json)과 같은 형식으로 작성합니다. 호스트에 있는 파일을 컨테이너의 임시 경로에 복사한 다음 색인합니다.

```bash
docker compose cp ./documents.json search:/tmp/documents.json
docker compose exec -T search python main.py index /tmp/documents.json
```

## 5. 외부에 공개하는 경우

Guacamole은 관리용 접속 경로입니다. 외부 공개에는 서버 운영진과 사용할 도메인, DNS, 80·443 포트, 기존 프록시 설정을 확인합니다. 서버 호스트에서 Caddy를 사용한다면 아래처럼 실제 도메인을 연결합니다.

```caddyfile
search.example.org {
    reverse_proxy 127.0.0.1:18001
}
```

기존 가상 호스트를 유지하고 운영진이 설정 검증 후 반영합니다. 프록시가 다른 컨테이너에 있다면 그 안의 127.0.0.1은 프록시 자체입니다. 이 경우 같은 Docker 네트워크에서 서비스 이름과 8000 포트를 사용하도록 운영진과 조정합니다. 외부 브라우저에서 HTTPS 인증서와 검색을 확인합니다. 스터디 내부용이면 프록시에 접근 제한을 적용하세요. 로컬 수집용 `main.py serve`는 공개하지 않습니다.

## 6. 업데이트와 백업

업데이트 전에 현재 커밋과 DB 사본을 남깁니다. 아래 명령은 SQLite 온라인 백업 API를 사용합니다.

```bash
mkdir -p backups
STAMP=$(date +%Y%m%d-%H%M%S)
git rev-parse HEAD > "backups/$STAMP.commit"
docker compose exec -T search python -c 'import sqlite3; src=sqlite3.connect("data/search.sqlite3"); dst=sqlite3.connect("/tmp/backup.db"); src.backup(dst); print(dst.execute("PRAGMA integrity_check").fetchone())'
docker compose cp search:/tmp/backup.db "backups/$STAMP.db"
```

검사 결과가 `ok`인지 확인하고 백업 파일을 서버 밖에도 보관합니다. 작업 트리가 깨끗하고 main 브랜치인지 확인한 뒤 진행합니다.

```bash
git status --short --branch
git pull --ff-only origin main
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:18001/health
```

코드만 이전으로 돌리려면 기록한 커밋을 `git switch --detach 커밋해시`로 선택하고 다시 빌드하세요. 정상화 후에는 `git switch main`으로 돌아갑니다.

## 7. 복원 연습

기존 서비스에 덮어쓰기 전에 별도 Compose 프로젝트와 새 볼륨에서 복원을 검증합니다. 아래에서 백업 경로를 실제 파일로 지정합니다.

```bash
read -r -p "복원할 백업 파일 경로 > " SNAPSHOT
docker compose -p gnuvil-restore build search
docker compose -p gnuvil-restore run --rm -T search python -c 'import sys, pathlib; pathlib.Path("data/search.sqlite3").write_bytes(sys.stdin.buffer.read())' < "$SNAPSHOT"
GNUVIL_PORT=18009 GNUVIL_DEMO=0 docker compose -p gnuvil-restore up -d
curl -fsS http://127.0.0.1:18009/health
```

18009가 빈 포트인지 먼저 확인하고 웹 화면에서 문서 수와 대표 검색어 결과를 대조하세요. 복원본을 사용하려면 기존 서비스를 중지하고 복원 프로젝트 이름과 포트를 해당 운영 폴더의 .env에 반영한 뒤 다시 기동합니다. 연습만 끝낼 때는 `docker compose -p gnuvil-restore down`을 실행합니다. 일반 종료는 `docker compose down`이며 `-v`를 추가하면 DB 볼륨까지 삭제됩니다.
