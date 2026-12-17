(function () {
  "use strict";

  var REPO = window.YUCANG_REPO;
  var pane = document.getElementById("repo-pane");
  var treeRoot = document.getElementById("repo-tree");
  var numberFormat = new Intl.NumberFormat("zh-CN");

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatBytes(bytes) {
    if (bytes === null || bytes === undefined) return "—";
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / 1024 / 1024).toFixed(1) + " MB";
  }

  function formatNumber(value) {
    return numberFormat.format(Number(value) || 0);
  }

  function countFiles(node) {
    if (node.type === "file") return 1;
    return (node.children || []).reduce(function (total, child) {
      return total + countFiles(child);
    }, 0);
  }

  function findNode(nodes, path) {
    for (var i = 0; i < nodes.length; i += 1) {
      if (nodes[i].path === path) return nodes[i];
      if (nodes[i].type === "dir") {
        var found = findNode(nodes[i].children || [], path);
        if (found) return found;
      }
    }
    return null;
  }

  function focusPane() {
    var narrow = window.matchMedia("(max-width: 860px)").matches;
    if (narrow) {
      pane.scrollIntoView({ behavior: "smooth", block: "start" });
    } else {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  /* ------------------------------------------------------------- markdown */

  function inline(text) {
    var html = escapeHtml(text);
    html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
    html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    html = html.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, function (match, label, href) {
      return '<a href="' + href + '" target="_blank" rel="noopener">' + label + "</a>";
    });
    return html;
  }

  function renderMarkdown(source) {
    var lines = String(source).replace(/\r\n?/g, "\n").split("\n");
    var out = [];
    var inCode = false;
    var codeLines = [];
    var listOpen = null;

    function closeList() {
      if (listOpen) {
        out.push("</" + listOpen + ">");
        listOpen = null;
      }
    }

    lines.forEach(function (line) {
      if (/^\s*```/.test(line)) {
        if (inCode) {
          out.push('<pre class="md-code"><code>' + escapeHtml(codeLines.join("\n")) + "</code></pre>");
          codeLines = [];
          inCode = false;
        } else {
          closeList();
          inCode = true;
        }
        return;
      }

      if (inCode) {
        codeLines.push(line);
        return;
      }

      if (!line.trim()) {
        closeList();
        return;
      }

      var heading = /^(#{1,6})\s+(.*)$/.exec(line);
      if (heading) {
        closeList();
        var level = heading[1].length;
        out.push("<h" + level + ">" + inline(heading[2]) + "</h" + level + ">");
        return;
      }

      if (/^\s*(-{3,}|\*{3,})\s*$/.test(line)) {
        closeList();
        out.push("<hr>");
        return;
      }

      if (/^>\s?/.test(line)) {
        closeList();
        out.push("<blockquote>" + inline(line.replace(/^>\s?/, "")) + "</blockquote>");
        return;
      }

      var bullet = /^\s*[-*+]\s+(.*)$/.exec(line);
      if (bullet) {
        if (listOpen !== "ul") {
          closeList();
          out.push("<ul>");
          listOpen = "ul";
        }
        out.push("<li>" + inline(bullet[1]) + "</li>");
        return;
      }

      var numbered = /^\s*\d+[.)]\s+(.*)$/.exec(line);
      if (numbered) {
        if (listOpen !== "ol") {
          closeList();
          out.push("<ol>");
          listOpen = "ol";
        }
        out.push("<li>" + inline(numbered[1]) + "</li>");
        return;
      }

      closeList();
      out.push("<p>" + inline(line) + "</p>");
    });

    if (inCode) {
      out.push('<pre class="md-code"><code>' + escapeHtml(codeLines.join("\n")) + "</code></pre>");
    }
    closeList();
    return out.join("\n");
  }

  /* ------------------------------------------------------------- pieces */

  function crumb(parts) {
    var wrap = document.createElement("div");
    wrap.className = "pane-crumb";

    parts.forEach(function (part, index) {
      if (index) {
        var separator = document.createElement("span");
        separator.className = "crumb-sep";
        separator.textContent = "/";
        wrap.appendChild(separator);
      }
      if (part.onClick) {
        var button = document.createElement("button");
        button.type = "button";
        button.textContent = part.label;
        button.addEventListener("click", part.onClick);
        wrap.appendChild(button);
      } else {
        var span = document.createElement("span");
        span.className = "is-current";
        span.textContent = part.label;
        wrap.appendChild(span);
      }
    });

    return wrap;
  }

  function breadCrumbs(path) {
    var parts = path.split("/");
    var crumbs = [{ label: "yucang", onClick: openLanding }];
    var walked = "";

    parts.forEach(function (name, index) {
      walked = walked ? walked + "/" + name : name;
      if (index === parts.length - 1) {
        crumbs.push({ label: name });
      } else {
        var target = walked;
        crumbs.push({
          label: name,
          onClick: function () {
            var node = findNode(REPO.tree, target);
            if (node) openDir(node);
          },
        });
      }
    });

    return crumbs;
  }

  function pill(text) {
    var span = document.createElement("span");
    span.className = "pill";
    span.textContent = text;
    return span;
  }

  function fileGlyph(node) {
    if (node.type === "dir") return "▸";
    return (node.ext || "txt").slice(0, 4);
  }

  function fileRow(node) {
    var row = document.createElement("button");
    row.type = "button";
    row.className = "file-row";

    var note = node.type === "dir" ? (node.note || "") : (node.truncated ? "内容过长，已截断" : "");
    var size = node.type === "dir"
      ? countFiles(node) + " 个文件"
      : formatBytes(node.size);

    row.innerHTML =
      '<span class="file-icon">' + escapeHtml(fileGlyph(node)) + "</span>" +
      '<span class="file-name">' + escapeHtml(node.name) + "</span>" +
      '<span class="file-note">' + escapeHtml(note) + "</span>" +
      '<span class="file-size">' + escapeHtml(size) + "</span>";

    row.addEventListener("click", function () {
      if (node.type === "dir") openDir(node);
      else openFile(node);
    });
    return row;
  }

  function codeBlock(text) {
    var lines = String(text).replace(/\r\n?/g, "\n").split("\n");
    var html = '<pre class="code-block"><code>';
    for (var i = 0; i < lines.length; i += 1) {
      html += '<span class="code-line"><span class="code-no">' + (i + 1) +
        '</span><span class="code-body">' + escapeHtml(lines[i]) + "</span></span>";
    }
    html += "</code></pre>";

    var holder = document.createElement("div");
    holder.className = "code-wrap";
    holder.innerHTML = html;
    return holder;
  }

  function actionButton(label, active) {
    var button = document.createElement("button");
    button.type = "button";
    button.className = "file-btn" + (active ? " is-active" : "");
    button.textContent = label;
    return button;
  }

  function linkButton(label, href) {
    var link = document.createElement("a");
    link.className = "file-btn";
    link.href = href;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = label;
    return link;
  }

  function copyButton(text) {
    var button = actionButton("复制内容", false);
    button.addEventListener("click", function () {
      function done() {
        button.textContent = "已复制";
        window.setTimeout(function () {
          button.textContent = "复制内容";
        }, 1500);
      }

      function fallback() {
        var area = document.createElement("textarea");
        area.value = text;
        area.style.position = "fixed";
        area.style.opacity = "0";
        document.body.appendChild(area);
        area.select();
        try {
          document.execCommand("copy");
          done();
        } catch (error) {
          button.textContent = "复制失败";
        }
        document.body.removeChild(area);
      }

      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, fallback);
      } else {
        fallback();
      }
    });
    return button;
  }

  /* ------------------------------------------------------------- views */

  function setActive(path) {
    Array.prototype.forEach.call(treeRoot.querySelectorAll(".tree-row"), function (row) {
      row.classList.toggle("is-active", row.dataset.path === path);
    });
  }

  function clearPane() {
    pane.textContent = "";
  }

  function openLanding() {
    setActive(null);
    clearPane();
    pane.appendChild(crumb([{ label: "yucang" }, { label: "main" }]));

    var title = document.createElement("h1");
    title.className = "pane-title";
    title.textContent = REPO.repo.title;
    pane.appendChild(title);

    var desc = document.createElement("p");
    desc.className = "pane-desc";
    desc.textContent = REPO.repo.note;
    pane.appendChild(desc);

    var stats = document.createElement("div");
    stats.className = "pane-stats";
    [
      REPO.repo.documents + " 篇语料",
      formatNumber(REPO.repo.cjk_chars) + " 字",
      REPO.repo.sentences + " 句",
      "档案版本 " + REPO.repo.version,
      REPO.repo.file_count + " 个文件",
    ].forEach(function (text) {
      stats.appendChild(pill(text));
    });
    pane.appendChild(stats);

    var table = document.createElement("div");
    table.className = "file-table";
    REPO.tree.forEach(function (node) {
      table.appendChild(fileRow(node));
    });
    pane.appendChild(table);

    var readme = findNode(REPO.tree, "README.md");
    if (readme && readme.content) {
      var section = document.createElement("section");
      section.className = "readme";
      var label = document.createElement("p");
      label.className = "readme-label";
      label.textContent = "README.MD";
      section.appendChild(label);
      var body = document.createElement("div");
      body.className = "md-body";
      body.innerHTML = renderMarkdown(readme.content);
      section.appendChild(body);
      pane.appendChild(section);
    }
  }

  function openDir(node) {
    if (!node) return;
    setActive(node.path);
    clearPane();
    pane.appendChild(crumb(breadCrumbs(node.path)));

    var title = document.createElement("h1");
    title.className = "pane-title";
    title.textContent = node.name + "/";
    pane.appendChild(title);

    if (node.note) {
      var desc = document.createElement("p");
      desc.className = "pane-desc";
      desc.textContent = node.note;
      pane.appendChild(desc);
    }

    var stats = document.createElement("div");
    stats.className = "pane-stats";
    stats.appendChild(pill(countFiles(node) + " 个文件"));
    pane.appendChild(stats);

    var table = document.createElement("div");
    table.className = "file-table";
    if (!node.children.length) {
      var empty = document.createElement("p");
      empty.className = "empty-note";
      empty.textContent = "这个目录还是空的。";
      pane.appendChild(empty);
    } else {
      node.children.forEach(function (child) {
        table.appendChild(fileRow(child));
      });
      pane.appendChild(table);
    }

    focusPane();
  }

  function openFile(node) {
    if (!node) return;
    setActive(node.path);
    clearPane();
    pane.appendChild(crumb(breadCrumbs(node.path)));

    var head = document.createElement("div");
    head.className = "file-head";

    var titleWrap = document.createElement("div");
    var title = document.createElement("h1");
    title.className = "pane-title";
    title.textContent = node.name;
    titleWrap.appendChild(title);

    var meta = document.createElement("p");
    meta.className = "file-meta";
    meta.textContent = [
      (node.ext || "text").toUpperCase(),
      formatBytes(node.size),
      node.lines ? formatNumber(node.lines) + " 行" : "二进制",
      node.content ? formatNumber(node.content.length) + " 字符" : "",
    ].filter(Boolean).join(" · ");
    titleWrap.appendChild(meta);
    head.appendChild(titleWrap);

    var actions = document.createElement("div");
    actions.className = "file-actions";
    head.appendChild(actions);
    pane.appendChild(head);

    if (node.binary || node.content === undefined) {
      actions.appendChild(linkButton("打开文件 ↗", node.href));

      var box = document.createElement("div");
      box.className = "binary-box";
      var boxTitle = document.createElement("p");
      boxTitle.className = "binary-title";
      boxTitle.textContent = "这是二进制文件";
      box.appendChild(boxTitle);
      var boxText = document.createElement("p");
      boxText.className = "binary-text";
      boxText.textContent = "网页里不展开预览，直接打开原文件查看；PDF 与图片会在新标签中打开。";
      box.appendChild(boxText);
      var boxLink = document.createElement("a");
      boxLink.className = "binary-link";
      boxLink.href = node.href;
      boxLink.target = "_blank";
      boxLink.rel = "noopener";
      boxLink.textContent = "打开 " + node.name + " ↗";
      box.appendChild(boxLink);
      pane.appendChild(box);
      focusPane();
      return;
    }

    var preview = null;
    var source = null;
    var isMarkdown = /\.(md|markdown)$/i.test(node.name);

    if (isMarkdown) {
      var previewButton = actionButton("预览", true);
      var sourceButton = actionButton("源码", false);
      actions.appendChild(previewButton);
      actions.appendChild(sourceButton);

      preview = document.createElement("div");
      preview.className = "md-body";
      preview.innerHTML = renderMarkdown(node.content);

      source = document.createElement("div");
      source.className = "code-wrap";
      source.hidden = true;
      source.appendChild(codeBlock(node.content));

      previewButton.addEventListener("click", function () {
        preview.hidden = false;
        source.hidden = true;
        previewButton.classList.add("is-active");
        sourceButton.classList.remove("is-active");
      });

      sourceButton.addEventListener("click", function () {
        preview.hidden = true;
        source.hidden = false;
        previewButton.classList.remove("is-active");
        sourceButton.classList.add("is-active");
      });
    }

    actions.appendChild(copyButton(node.content));
    actions.appendChild(linkButton("打开文件 ↗", node.href));

    if (isMarkdown) {
      pane.appendChild(preview);
      pane.appendChild(source);
    } else {
      pane.appendChild(codeBlock(node.content));
    }

    if (node.truncated) {
      var more = document.createElement("p");
      more.className = "md-more";
      more.textContent = "文件较长，这里只展示前 24 万字符；完整内容请打开原文件。";
      pane.appendChild(more);
    }

    focusPane();
  }

  /* ------------------------------------------------------------- tree */

  function buildList(nodes, depth) {
    var list = document.createElement("ul");
    list.className = "tree-list";
    list.style.setProperty("--depth", String(depth));

    nodes.forEach(function (node) {
      var item = document.createElement("li");

      if (node.type === "dir") {
        var dirButton = document.createElement("button");
        dirButton.type = "button";
        dirButton.className = "tree-row is-dir";
        dirButton.dataset.path = node.path;
        dirButton.innerHTML =
          '<span class="tree-caret">▾</span>' +
          '<span class="tree-name">' + escapeHtml(node.name) + "</span>" +
          '<span class="tree-count">' + countFiles(node) + "</span>";

        var children = buildList(node.children || [], depth + 1);
        dirButton.addEventListener("click", function () {
          var closed = !children.hidden;
          children.hidden = closed;
          dirButton.classList.toggle("is-closed", closed);
          dirButton.querySelector(".tree-caret").textContent = closed ? "▸" : "▾";
        });

        item.appendChild(dirButton);
        item.appendChild(children);
      } else {
        var fileButton = document.createElement("button");
        fileButton.type = "button";
        fileButton.className = "tree-row is-file";
        fileButton.dataset.path = node.path;
        fileButton.innerHTML =
          '<span class="tree-caret tree-caret-file"></span>' +
          '<span class="tree-name">' + escapeHtml(node.name) + "</span>" +
          '<span class="tree-ext">' + escapeHtml(node.ext || "") + "</span>";
        fileButton.addEventListener("click", function () {
          openFile(node);
        });
        item.appendChild(fileButton);
      }

      list.appendChild(item);
    });

    return list;
  }

  function renderTree() {
    treeRoot.textContent = "";
    treeRoot.appendChild(buildList(REPO.tree, 0));
  }

  function fillHeader() {
    document.getElementById("repo-tagline").textContent = REPO.repo.note;
    document.getElementById("repo-stat-files").textContent = REPO.repo.file_count + " 个文件";
    document.getElementById("repo-stat-chars").textContent =
      REPO.repo.documents + " 篇 / " + formatNumber(REPO.repo.cjk_chars) + " 字";
    document.getElementById("repo-stat-version").textContent = "档案 " + REPO.repo.version;
    document.getElementById("repo-generated").textContent = "生成于 " + REPO.repo.generated_at;
  }

  function setupToggle() {
    var toggle = document.getElementById("tree-toggle");
    var side = document.querySelector(".repo-side");
    if (!toggle || !side) return;
    toggle.addEventListener("click", function () {
      var collapsed = side.classList.toggle("is-collapsed");
      toggle.textContent = collapsed ? "展开" : "收起";
      toggle.setAttribute("aria-expanded", String(!collapsed));
    });
  }

  function init() {
    if (!REPO || !Array.isArray(REPO.tree)) {
      pane.textContent = "没有找到 repo-data.js。先在项目根目录运行 python tools/build_repo.py，再刷新本页。";
      return;
    }
    fillHeader();
    renderTree();
    setupToggle();
    openLanding();
  }

  init();
})();
