const $ = (selector) => document.querySelector(selector);
const input = $("#q");
const params = new URLSearchParams(location.search);
const query = (params.get("q") || "").trim();
const savedView = params.get("saved") === "1";
const mode = $("#mode");
const rank = $("#rank");
const notice = $("#notice");
const results = $("#results");
const suggestions = $("#suggestions");
const size = 8;
const page = Math.max(
  1,
  Math.min(1000000, Math.floor(Number(params.get("page"))) || 1),
);
mode.value = params.get("mode") === "OR" ? "OR" : "AND";
rank.value = params.get("rank") === "tfidf" ? "tfidf" : "bm25";
input.value = query;
$("#guide").onclick = () => $("dialog").showModal();

function element(name, text) {
  const node = document.createElement(name);
  if (text !== undefined) node.textContent = text;
  return node;
}

function urlFor(q, number = 1) {
  return (
    "/?" +
    new URLSearchParams({ q, mode: mode.value, rank: rank.value, page: number })
  );
}

function link(text, url) {
  const a = element("a", text);
  a.href = url;
  return a;
}

async function get(url) {
  const response = await fetch(url);
  const data = await response.json();
  if (!response.ok)
    throw new Error(data.error || "요청을 처리하지 못했습니다.");
  return data;
}

$("form[role]").onsubmit = (event) => {
  event.preventDefault();
  if (input.value.trim()) location.assign(urlFor(input.value.trim()));
  else input.focus();
};
mode.onchange = rank.onchange = () => location.assign(urlFor(query));

let timer;
let version = 0;
function closeSuggestions() {
  clearTimeout(timer);
  version++;
  suggestions.hidden = true;
}
input.oninput = () => {
  closeSuggestions();
  const current = version;
  const value = input.value.trim();
  if (!value) return;
  timer = setTimeout(async () => {
    try {
      const items = await get("/suggest?" + new URLSearchParams({ q: value }));
      if (version !== current) return;
      suggestions.replaceChildren(
        ...items.map((item) => link(item, urlFor(item))),
      );
      suggestions.hidden = !items.length;
    } catch {
      closeSuggestions();
    }
  }, 180);
};
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closeSuggestions();
});
document.addEventListener("click", (e) => {
  if (!e.target.closest("form[role]")) closeSuggestions();
});

const key = "gnuvil.saved.v1";
function readSaved() {
  try {
    return JSON.parse(localStorage.getItem(key) || "[]");
  } catch {
    return [];
  }
}

function highlighted(text) {
  const node = document.createDocumentFragment();
  const tokens = query
    .normalize("NFKC")
    .toLowerCase()
    .match(/[a-z0-9]+|[가-힣]+/g);
  if (!tokens || savedView) return document.createTextNode(text);
  const pattern = new RegExp("(" + tokens.join("|") + ")", "gi");
  text
    .split(pattern)
    .forEach((part, i) => node.append(i % 2 ? element("mark", part) : part));
  return node;
}

function renderDoc(doc) {
  const url = new URL(doc.url);
  if (!["http:", "https:"].includes(url.protocol)) return;
  const article = element("article");
  const heading = element("h2");
  const source = link("", url.href);
  source.target = "_blank";
  source.rel = "noopener noreferrer";
  source.append(highlighted(doc.title || doc.url));
  heading.append(source);
  const body = element("p");
  body.append(highlighted(doc.snippet));
  const save = element("button");
  save.innerHTML = '<svg><use href="#bookmark"/></svg>';
  function setSaved(on) {
    save.setAttribute("aria-pressed", on);
    save.title = on ? "저장 취소" : "문서 저장";
    save.setAttribute("aria-label", save.title + " · " + doc.title);
  }
  setSaved(readSaved().some((item) => item.url === doc.url));
  save.onclick = () => {
    const current = readSaved();
    const next = current.filter((item) => item.url !== doc.url);
    const add = current.length === next.length;
    if (add) next.unshift(doc);
    try {
      localStorage.setItem(key, JSON.stringify(next));
      setSaved(add);
      if (savedView) showSaved();
    } catch {
      notice.textContent = "브라우저의 저장 공간과 권한을 확인해 주세요.";
    }
  };
  article.append(element("small", url.host), heading, body, save);
  results.append(article);
}

function showSaved() {
  const docs = readSaved();
  results.replaceChildren();
  notice.textContent = docs.length
    ? "저장한 문서 " + docs.length + "건"
    : "저장한 문서가 없습니다. 검색 결과의 북마크를 눌러 보세요.";
  docs.forEach(renderDoc);
}

async function showResults() {
  $("#filters").hidden = false;
  notice.textContent = "문서를 찾고 있습니다…";
  const request = new URLSearchParams({
    q: query,
    mode: mode.value,
    rank: rank.value,
    limit: size,
    offset: (page - 1) * size,
  });
  const data = await get("/search?" + request);
  const pages = Math.ceil(data.total / size);
  if (!pages) {
    notice.textContent =
      "검색 결과가 없습니다. 더 짧은 단어를 쓰거나 검색 조건을 바꿔 보세요.";
    return;
  }
  if (page > pages) return location.replace(urlFor(query, pages));
  notice.textContent =
    "검색 결과 " + data.total + "건 · " + data.elapsed_ms + " ms";
  data.results.forEach(renderDoc);
  if (pages === 1) return;
  const nav = $("#pages");
  if (page > 1) nav.append(link("이전", urlFor(query, page - 1)));
  const start = Math.max(1, Math.min(page - 2, pages - 4));
  for (let i = start; i <= Math.min(pages, start + 4); i++) {
    const item = link(i, urlFor(query, i));
    if (i === page) item.setAttribute("aria-current", "page");
    nav.append(item);
  }
  if (page < pages) nav.append(link("다음", urlFor(query, page + 1)));
}

get("/health")
  .then((data) => {
    $("#count").textContent =
      "색인된 문서 " + data.documents.toLocaleString() + "건";
    if (!data.documents && !savedView && !query)
      notice.textContent = "아직 색인된 문서가 없습니다.";
  })
  .catch(() => {
    $("#count").textContent = "색인 상태 확인 실패";
  });

if (savedView || query) {
  document.body.classList.add("list");
  document.title = (savedView ? "저장한 문서" : query) + " · Gnuvil";
  if (savedView) showSaved();
  else
    showResults().catch((error) => {
      notice.textContent = error.message;
    });
} else {
  get("/topics")
    .then((items) => {
      if (!items.length) return;
      const topics = $("#topics");
      topics.append(
        element("span", "추천 검색어"),
        ...items.map((q) => link(q, urlFor(q))),
      );
      topics.hidden = false;
    })
    .catch(() => {});
}
