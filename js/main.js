/* O'Smash Montereau, interactions (vanilla JS, sans dépendance) */
(() => {
  document.documentElement.classList.remove("no-js");

  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => [...c.querySelectorAll(s)];
  const euro = (n) =>
    n.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €";
  const icon = (id) =>
    `<svg aria-hidden="true" focusable="false"><use href="assets/icons.svg#${id}"></use></svg>`;
  const esc = (s) =>
    String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* ---------- Header ---------- */
  const header = $(".site-header");
  if (header && !header.classList.contains("is-solid")) {
    const onScroll = () => header.classList.toggle("is-scrolled", window.scrollY > 20);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  /* ---------- Menu mobile ---------- */
  const toggle = $(".nav-toggle");
  const nav = $("#nav");
  if (toggle && nav) {
    const setOpen = (open) => {
      nav.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Fermer le menu" : "Ouvrir le menu");
      $("use", toggle).setAttribute("href", `assets/icons.svg#${open ? "i-x" : "i-menu"}`);
    };
    toggle.addEventListener("click", () => setOpen(!nav.classList.contains("is-open")));
    $$("a", nav).forEach((a) => a.addEventListener("click", () => setOpen(false)));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && nav.classList.contains("is-open")) {
        setOpen(false);
        toggle.focus();
      }
    });
  }

  /* ---------- Ouvert / fermé (heure de Paris) ---------- */
  const parisNow = () => {
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Europe/Paris", weekday: "short", hour: "2-digit", minute: "2-digit", hour12: false,
    }).formatToParts(new Date());
    const get = (t) => parts.find((p) => p.type === t).value;
    const day = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(get("weekday"));
    return { day, min: (parseInt(get("hour"), 10) % 24) * 60 + parseInt(get("minute"), 10) };
  };
  const hhmm = (m) => {
    const h = Math.floor(m / 60) % 24;
    const mm = m % 60;
    return `${h}h${mm ? String(mm).padStart(2, "0") : ""}`;
  };

  const status = () => {
    if (typeof INFO === "undefined") return null;
    const { day, min } = parisNow();
    const today = INFO.hours[day] || [];
    const slot = today.find(([o, c]) => min >= o && min < c);
    if (slot) return { open: true, text: `Ouvert jusqu'à ${hhmm(slot[1])}` };
    const later = today.find(([o]) => o > min);
    if (later) return { open: false, text: `Fermé, ouverture à ${hhmm(later[0])}` };
    for (let i = 1; i <= 7; i++) {
      const d = (day + i) % 7;
      const s = INFO.hours[d];
      if (s && s.length) {
        const name = i === 1 ? "demain" : ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"][d];
        return { open: false, text: `Fermé, ouverture ${name} à ${hhmm(s[0][0])}` };
      }
    }
    return null;
  };

  const st = status();
  $$("[data-open-status]").forEach((el) => {
    if (!st) return;
    el.classList.add(st.open ? "is-open" : "is-closed");
    $(".status-text", el).textContent = st.text;
  });

  const hoursTable = $("#hours");
  if (hoursTable && typeof INFO !== "undefined") {
    const { day } = parisNow();
    const order = [1, 2, 3, 4, 5, 6, 0];
    const names = ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"];
    hoursTable.innerHTML =
      `<caption class="sr-only">Horaires d'ouverture</caption><tbody>` +
      order
        .map((d) => {
          const s = INFO.hours[d];
          const txt = s.length ? s.map(([o, c]) => `${hhmm(o)} à ${c === 1440 ? "minuit" : hhmm(c)}`).join(", ") : "Fermé";
          return `<tr class="${d === day ? "today" : ""}"><th scope="row">${names[d]}${d === day ? ' <span class="sr-only">(aujourd\'hui)</span>' : ""}</th><td>${txt}</td></tr>`;
        })
        .join("") +
      `</tbody>`;
  }

  /* ---------- Signatures (accueil) ---------- */
  const bento = $("#signatures");
  if (bento && typeof MENU !== "undefined") {
    const all = MENU.flatMap((c) => c.items || []);
    const pick = (n) => all.find((i) => i.name === n);
    const sigs = [
      ["Smash Honey", "sig--a", "Double steak, double cheddar, chèvre et miel."],
      ["Smash Mountain", "sig--b", "Double steak, galette de pomme de terre et raclette."],
      ["Monster Smash", "sig--c", "Quatre steaks et quatre tranches de cheddar."],
      ["Tasty Smash", "sig--d", ""],
    ];
    bento.innerHTML = sigs
      .map(([n, cls, line]) => {
        const it = pick(n);
        return `<a class="sig ${cls}" href="carte.html#burgers">
          <img src="${IMG(PHOTO[it.photo], 1000)}" srcset="${IMG(PHOTO[it.photo], 600)} 600w, ${IMG(PHOTO[it.photo], 1100)} 1100w" sizes="(max-width: 900px) 100vw, 50vw" alt="${esc(n)} : ${esc(it.desc)}" loading="lazy" decoding="async">
          <span class="price-tag">${euro(it.price)}</span>
          <h3>${esc(n)}</h3>
          ${line ? `<p>${esc(line)}</p>` : ""}
        </a>`;
      })
      .join("");
  }

  /* ---------- Page carte ---------- */
  const menuRoot = $("#menu-root");
  if (menuRoot && typeof MENU !== "undefined") {
    let mode = "seul";

    const tag = (t) => {
      if (t === "Spicy") return `<span class="tag tag--spicy">${icon("i-flame")}Spicy</span>`;
      return `<span class="tag">${esc(t)}</span>`;
    };

    const priceOf = (it) => (mode === "menu" && it.menu ? it.menu : it.price);

    const dish = (it) => `
      <article class="dish">
        <div class="dish-media">
          <img src="${IMG(PHOTO[it.photo], 640)}" srcset="${IMG(PHOTO[it.photo], 420)} 420w, ${IMG(PHOTO[it.photo], 760)} 760w" sizes="(max-width: 640px) 100vw, 380px" alt="${esc(it.name)}" width="640" height="480" loading="lazy" decoding="async">
          ${it.tags && it.tags.length ? `<div class="dish-tags">${it.tags.map(tag).join("")}</div>` : ""}
        </div>
        <div class="dish-body">
          <div class="dish-top">
            <h3>${esc(it.name)}</h3>
            <span class="price-tag" data-price>${it.from ? '<span class="price-from">dès</span>' : ""}${euro(priceOf(it))}</span>
          </div>
          <p>${esc(it.desc)}</p>
          ${it.menu ? `<div class="dish-foot" data-foot>${mode === "menu" ? `Seul : ${euro(it.price)}` : it.menuSame ? "Menu au même prix" : `En menu : ${euro(it.menu)}`}</div>` : ""}
        </div>
      </article>`;

    const render = () => {
      menuRoot.innerHTML = MENU.map((cat) => {
        const head = `
          <div class="menu-cat-head">
            <h2 class="display">${esc(cat.title)}</h2>
            ${cat.intro ? `<p>${esc(cat.intro)}</p>` : ""}
          </div>`;
        const body = cat.list
          ? `<div class="drinks">
              <div class="drinks-photo"><img src="${IMG(PHOTO[cat.photoBanner], 900)}" alt="Canettes de sodas bien fraîches" loading="lazy" decoding="async"></div>
              <ul class="drinks-list">${cat.list.map(([n, p]) => `<li><span class="n">${esc(n)}</span><span class="p">${euro(p)}</span></li>`).join("")}</ul>
            </div>`
          : `<div class="dish-grid">${cat.items.map(dish).join("")}</div>`;
        return `<section class="menu-cat" id="${cat.id}" aria-labelledby="${cat.id}-t"><div class="wrap">${head.replace('<h2 class="display">', `<h2 class="display" id="${cat.id}-t">`)}${body}</div></section>`;
      }).join("");
    };
    render();

    $$(".mode-switch button").forEach((b) =>
      b.addEventListener("click", () => {
        mode = b.dataset.mode;
        $$(".mode-switch button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
        const items = MENU.find((c) => c.id === "burgers").items;
        // Mise à jour ciblée des prix de la catégorie burgers
        $$("#burgers .dish").forEach((el, i) => {
          const it = items[i];
          $("[data-price]", el).innerHTML = euro(priceOf(it));
          const foot = $("[data-foot]", el);
          if (foot) foot.textContent = mode === "menu" ? `Seul : ${euro(it.price)}` : it.menuSame ? "Menu au même prix" : `En menu : ${euro(it.menu)}`;
        });
        $("#mode-live").textContent = mode === "menu" ? "Prix des burgers affichés en menu (accompagnement + boisson)." : "Prix affichés à l'unité.";
      })
    );

    // Lien direct (ex. carte.html#burgers) : la carte est rendue en JS, on rejoue l'ancre
    if (location.hash) {
      const target = document.getElementById(location.hash.slice(1));
      const jump = () => target && target.scrollIntoView({ behavior: "instant" });
      jump();
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(jump);
      window.addEventListener("load", jump, { once: true });
    }

    // Catégorie active dans la barre collante
    const links = $$(".cat-nav a");
    const map = new Map(links.map((a) => [a.getAttribute("href").slice(1), a]));
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (!e.isIntersecting) return;
          links.forEach((l) => {
            l.classList.remove("is-active");
            l.removeAttribute("aria-current");
          });
          const a = map.get(e.target.id);
          if (a) {
            a.classList.add("is-active");
            a.setAttribute("aria-current", "true");
            // Défilement horizontal de la barre seulement (ne pas interrompre le scroll de la page)
            const bar = a.closest("ul");
            const ar = a.getBoundingClientRect(), br = bar.getBoundingClientRect();
            bar.scrollTo({ left: bar.scrollLeft + ar.left - br.left - br.width / 2 + ar.width / 2 });
          }
        });
      },
      { rootMargin: "-45% 0px -50% 0px" }
    );
    $$(".menu-cat").forEach((s) => io.observe(s));
  }


  /* ---------- Année ---------- */
  $$("[data-year]").forEach((el) => (el.textContent = new Date().getFullYear()));
})();

/* ---------- Vidéos TikTok : lecteur officiel chargé seulement au clic ---------- */
document.querySelectorAll("[data-tiktok]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const id = btn.dataset.tiktok;
    const frame = document.createElement("iframe");
    frame.src = `https://www.tiktok.com/player/v1/${id}?autoplay=1&music_info=1&description=1&rel=0`;
    frame.title = btn.getAttribute("aria-label").replace("Lire la vidéo", "Vidéo");
    frame.allow = "autoplay; encrypted-media; fullscreen; picture-in-picture; clipboard-write";
    frame.allowFullscreen = true;
    btn.replaceWith(frame);
    frame.focus();
  });
});

/* ---------- Google Maps : chargé uniquement après consentement ---------- */
(() => {
  const KEY = "osmash-consent-maps";
  const box = document.getElementById("map");
  const store = {
    get: () => { try { return localStorage.getItem(KEY); } catch (e) { return null; } },
    set: (v) => { try { localStorage.setItem(KEY, v); } catch (e) {} },
    clear: () => { try { localStorage.removeItem(KEY); } catch (e) {} },
  };
  const loadMap = () => {
    if (!box) return;
    const f = document.createElement("iframe");
    f.title = "Plan d'accès à O'Smash, 15 rue Jean Jaurès à Montereau-Fault-Yonne";
    f.src = "https://www.google.com/maps?q=O'Smash+Restaurant+Montereau,+15+Rue+Jean+Jaur%C3%A8s,+77130+Montereau-Fault-Yonne&z=16&output=embed";
    f.loading = "lazy";
    f.referrerPolicy = "no-referrer-when-downgrade";
    box.replaceChildren(f);
  };
  if (box) {
    if (store.get() === "oui") loadMap();
    const btn = box.querySelector("[data-map-accept]");
    if (btn) btn.addEventListener("click", () => {
      const remember = box.querySelector("[data-map-remember]");
      if (remember && remember.checked) store.set("oui");
      loadMap();
    });
  }
  document.querySelectorAll("[data-map-reset]").forEach((b) =>
    b.addEventListener("click", () => {
      store.clear();
      location.reload();
    })
  );
})();
