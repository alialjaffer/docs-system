/* Hover preview and backlinks for the docs system. */
(() => {
  const current = location.pathname.endsWith("/") ? location.pathname : location.pathname + "/";
  const cache = new Map();
  let card = null;
  let showTimer = null;
  let hideTimer = null;
  let anchorLink = null;
  const ANCHORED = CSS.supports("anchor-name: --a");

  function ensureCard() {
    if (card) return card;
    card = document.createElement("div");
    card.className = "preview-card";
    card.setAttribute("popover", "manual");
    document.body.appendChild(card);
    card.addEventListener("mouseenter", () => clearTimeout(hideTimer));
    card.addEventListener("mouseleave", hide);
    return card;
  }

  function hide() {
    if (card?.matches(":popover-open")) card.hidePopover();
  }

  async function load(url) {
    if (cache.has(url)) return cache.get(url);
    const response = await fetch(url.replace(/\/?$/, "/") + "preview.json");
    if (!response.ok) throw new Error(`preview ${response.status}`);
    const { title, body } = await response.json();
    const result = { title: title || url, body };
    cache.set(url, result);
    return result;
  }

  function position(link) {
    if (ANCHORED) {
      if (anchorLink && anchorLink !== link) anchorLink.style.anchorName = "";
      link.style.anchorName = "--preview-anchor";
      anchorLink = link;
      return;
    }
    const rect = link.getBoundingClientRect();
    const width = Math.min(420, window.innerWidth - 32);
    let left = rect.left;
    if (left + width > window.innerWidth - 16) left = window.innerWidth - width - 16;
    let top = rect.bottom + 8;
    if (top + 240 > window.innerHeight) top = rect.top - 248;
    top = Math.min(Math.max(72, top), window.innerHeight - 240);
    card.style.left = Math.max(16, left) + "px";
    card.style.top = top + "px";
    card.style.width = width + "px";
  }

  function isDefinition(link) {
    return (
      link.closest(".md-content") !== null &&
      link.pathname.startsWith("/definitions/") &&
      link.pathname.replace(/\/$/, "") !== "/definitions"
    );
  }

  async function preview(link) {
    const url = new URL(link.href, location.href);
    if (url.origin !== location.origin) return;
    ensureCard();
    try {
      const { title, body } = await load(url.pathname);
      const heading = document.createElement("h3");
      heading.textContent = title;
      const text = document.createElement("p");
      text.textContent = body;
      const more = document.createElement("a");
      more.className = "preview-more";
      more.href = url.pathname;
      more.textContent = "Read more";
      card.replaceChildren(heading, text, more);
      position(link);
      if (!card.matches(":popover-open")) card.showPopover();
      document.dispatchEvent(
        new CustomEvent("docs:preview", { detail: { title, url: url.pathname } }),
      );
    } catch {
      hide();
    }
  }

  document.addEventListener("mouseover", (event) => {
    const link = event.target.closest("a[href]");
    if (!link || link.closest(".preview-card") || !isDefinition(link)) return;
    if (link.origin !== location.origin || link.pathname === current) return;
    if (link.hash && link.pathname === current) return;
    clearTimeout(showTimer);
    clearTimeout(hideTimer);
    showTimer = setTimeout(() => preview(link), 220);
  });

  document.addEventListener("mouseout", (event) => {
    const link = event.target.closest("a[href]");
    if (!link) return;
    clearTimeout(showTimer);
    hideTimer = setTimeout(hide, 180);
  });

  // Demo hook only: /four-hats/ep04/?preview=rest shows the card for a screenshot.
  const demo = new URLSearchParams(location.search).get("preview");
  if (demo) {
    setTimeout(() => {
      const link = [...document.querySelectorAll("a[href]")].find((a) => a.pathname.includes(demo));
      if (link) {
        preview(link);
      }
    }, 600);
  }
})();
