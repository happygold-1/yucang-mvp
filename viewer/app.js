(function () {
  "use strict";

  var DATA = null;
  var STORAGE_PREFIX = "yucang.verdicts.v1";
  var numberFormat = new Intl.NumberFormat("zh-CN");

  var SUBTITLES = {
    D1_function_words: "口语连接词 vs 书面虚词",
    D2_sentence_structure: "长定语、把 / 被、是…的",
    D3_sentence_rhythm: "句长、短句、标点密度",
  };

  var FUNCTION_WORDS = [
    "其实", "倒也", "偏要", "毕竟", "总之", "然而", "因此", "当然", "反正",
    "或许", "大概", "恐怕", "也许", "反而", "何尝", "无非", "只不过", "何况",
    "可见", "说到底", "还是", "就是", "只是", "但是", "所以", "那么", "这样",
    "也是", "而且", "甚至", "至于", "不过",
  ];
  var COLLOQUIAL = ["但是", "就是", "这样", "还是", "也是", "那么", "只是", "反而"];
  var WRITTEN = ["其实", "然而", "因此", "当然", "毕竟", "倒也", "或许", "大概"];
  var PUNCT_BOUND = "，。；：！？、\"'“”‘’（）()《》【】";
  var TRY_MIN_CJK = 300;
  var DATA_ERROR_HINT = "请先运行 tools/build_profile.py 生成 viewer/data-demo.js 或 viewer/data.js；下方“用我的文字建档”仍可使用。";

  var TRY_SAMPLE = [
    "操场上的夜跑，大概是校园里最挤的运动。晚上八点一过，跑道上全是人，快的从外侧超过去，慢的三五成群并排走，中间还夹着边走边打电话的人。我跑了两圈，被撞了三次肩膀，最后只能贴着最外道，一边躲一边跑。跑步的人觉得散步的人占了道，散步的人觉得跑道本来就是公共的，谁都能走。两边说的都有道理，可谁也没有让步。其实问题不在谁更有理，而在规则没有写清楚：哪条道是快跑，哪条道是慢走，超车该从哪边过。这些话说起来琐碎，写下来不过几行字，真贴到操场入口，争论会少很多。当然，规则也不是万能的。有人看见了照样并排走，有人戴着耳机根本听不见。可只要有大多数人照着做，剩下的人也会慢慢跟上。公共空间里的秩序，往往不是靠一次整顿，而是靠一个能被看见的默认做法。那天我跑完第五圈，忽然觉得，跑道和别的地方没什么不同：谁都想快一点，但总得给后面的人留一条道。",
  ].join("\n\n");

  var BUILDER_SAMPLES = [
    {
      title: "示例一：快递站的午后",
      text: "快递站的中午，队伍能从门口一直排到台阶下面。取件码一条条报出去，工作人员在货架间来回跑，手里抱着一摞纸箱，脸上已经没什么表情。我站在队伍里，前面还有十几个人，手机上的取件码亮着，却不敢锁屏。有人等急了，直接挤到窗口前面，说自己的件就在最外面，拿一下就走；后面的人立刻不乐意了，声音一层层叠上去。其实大家的理由都差不多：上课时间紧，午休只有这么一点，谁也不想把四十分钟花在排队上。但队伍不会因为谁着急就变短。学校后来设了自助取件柜，超时就要收费，于是又有人开始算：是花两块钱买时间，还是省下钱多等一会儿。这笔账不好算，因为每个人缺的东西不一样。我更在意的是另一个问题：代取、代拿、代排队，已经变成了一门小生意，价格从两块到五块不等，靠的是别人不愿意等。规则缺位的时候，时间就被标上了价。真要把这件事理顺，光靠加人手不够，还得让取件的时间和地点更分散，让着急的人有别的路可走。",
    },
    {
      title: "示例二：夜跑的人",
      text: "操场上的夜跑，大概是校园里最挤的运动。晚上八点一过，跑道上全是人，快的从外侧超过去，慢的三五成群并排走，中间还夹着边走边打电话的人。我跑了两圈，被撞了三次肩膀，最后只能贴着最外道，一边躲一边跑。跑步的人觉得散步的人占了道，散步的人觉得跑道本来就是公共的，谁都能走。两边说的都有道理，可谁也没有让步。其实问题不在谁更有理，而在规则没有写清楚：哪条道是快跑，哪条道是慢走，超车该从哪边过。这些话说起来琐碎，写下来不过几行字，真贴到操场入口，争论会少很多。当然，规则也不是万能的。有人看见了照样并排走，有人戴着耳机根本听不见。可只要有大多数人照着做，剩下的人也会慢慢跟上。公共空间里的秩序，往往不是靠一次整顿，而是靠一个能被看见的默认做法。那天我跑完第五圈，忽然觉得，跑道和别的地方没什么不同：谁都想快一点，但总得给后面的人留一条道。",
    },
    {
      title: "示例三：自习室的插座",
      text: "自习室里最抢手的不是座位，是插座。靠墙那一排桌子，早上七点就被人用书包、水杯、充电线占住，桌上摆着电脑，线拖得老长，路过的人得抬脚跨过去。我见过有人为了一个插座，在自习室坐了一整天，其实书没翻几页。也见过有人把插排带进来，一个人占四个口，旁边的人只能干看着。学校后来加了几个插座，情况好了一点，但没有根本解决。因为需求涨得比插座快，手机、平板、电脑，每样都要充电。这件事说起来很小，却挺让人无奈：一个本来用于学习的地方，最后变成了抢资源的地方。我不觉得应该指责谁，占座的人也只是想让设备撑到下课。但是如果一直靠抢，规则就等于没有。更合理的办法，是让公共座位上都有电，或者干脆把充电区和安静区分开。资源够用的时候，人才有余地讲风度。",
    },
  ];

  var COMPARISON = {
    question: {
      id: "Q03",
      topic: "校园快递取件与排队",
      meta: "短评 · 难度低 · 原创 · 校园观察",
    },
    template: {
      title: "模板稿",
      tag: "通用模板 / 无个人信息",
      note: "读完只知道“要互相理解”，不知道“我”怎么算这笔时间账。",
      paragraphs: [
        "近年来，随着网购的普及，校园快递取件难的问题越来越受到关注。",
        "一方面，快递数量增长很快，取件点的人手有限；另一方面，学生的时间也很紧张，排队会耽误上课和休息。",
        "因此，学校与快递企业应加强合作，优化取件流程，兼顾效率与公平。",
      ],
    },
    asset: {
      title: "资产稿",
      tag: "从示例语料改写 / 可回指",
      note: "保留了三个具体动作：排队、算时间账、指出代取的价格。",
      paragraphs: [
        {
          label: "你的原句",
          parts: [
            {
              text: "快递站的中午，队伍能从门口一直排到台阶下面。",
              trace: { offset: 0, quote: "快递站的中午，队伍能从门口一直排到台阶下面。" },
            },
            { text: "取件码一条条报出去，工作人员在货架间来回跑。" },
          ],
        },
        {
          label: "你改写",
          parts: [
            {
              text: "其实大家的理由都差不多：上课时间紧，午休只有这么一点，谁也不想把四十分钟花在排队上。",
              trace: { offset: 147, quote: "其实大家的理由都差不多：上课时间紧，午休只有这么一点，谁也不想把四十分钟花在排队上。" },
            },
            {
              text: "规则缺位的时候，时间就被标上了价。",
              trace: {
                offset: 325,
                quote: "规则缺位的时候，时间就被标上了价。",
                note: "与 D1 特征卡证据出自同一篇示例语料",
              },
            },
            { text: "所以有人开始算：是花两块钱买时间，还是省下钱多等一会儿。" },
          ],
        },
        {
          label: "AI 起稿",
          parts: [
            {
              text: "所以，取件难不能只看队伍多长，还要看取件点有没有把时间和地点安排得更分散。",
            },
          ],
        },
      ],
    },
  };

  function cjkLen(text) {
    var matches = String(text).match(/[\u4e00-\u9fff]/g);
    return matches ? matches.length : 0;
  }

  function isCJK(ch) {
    return /[\u4e00-\u9fff]/.test(ch);
  }

  function splitSentences(text) {
    var parts = String(text).match(/[^。！？!?\n]+[。！？!?]?/g) || [];
    var out = [];
    parts.forEach(function (part) {
      var sentence = part.trim();
      if (cjkLen(sentence) >= 2) out.push(sentence);
    });
    return out;
  }

  function countWords(text, words) {
    var ordered = words.slice().sort(function (left, right) {
      return right.length - left.length;
    });
    var counts = {};
    words.forEach(function (word) { counts[word] = 0; });
    var i = 0;
    while (i < text.length) {
      var matched = false;
      for (var k = 0; k < ordered.length; k += 1) {
        var word = ordered[k];
        if (text.substr(i, word.length) === word) {
          counts[word] += 1;
          i += word.length;
          matched = true;
          break;
        }
      }
      if (!matched) i += 1;
    }
    return counts;
  }

  function isLongAttributive(sentence) {
    var hits = 0;
    for (var i = 0; i < sentence.length; i += 1) {
      if (sentence[i] !== "的") continue;
      var j = i - 1;
      var count = 0;
      while (j >= 0 && count < 12) {
        var ch = sentence[j];
        if (PUNCT_BOUND.indexOf(ch) !== -1) break;
        if ("是在把被对将给让使".indexOf(ch) !== -1) break;
        if (isCJK(ch)) count += 1;
        j -= 1;
      }
      if (count >= 6 && i + 1 < sentence.length && isCJK(sentence[i + 1])) hits += 1;
    }
    return hits;
  }

  function normalizeInput(text) {
    return String(text)
      .replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n/, "")
      .split(/\r?\n/)
      .filter(function (line) { return !/^#{1,6}\s/.test(line.trim()); })
      .join("\n")
      .trim();
  }

  function clusterCount(text, words) {
    var counts = countWords(text, FUNCTION_WORDS);
    return words.reduce(function (sum, word) { return sum + (counts[word] || 0); }, 0);
  }

  function analyzeText(raw) {
    var body = normalizeInput(raw);
    var total = cjkLen(body);
    var sentences = splitSentences(body).map(function (text, index) {
      return {
        index: index + 1,
        text: text,
        cjk: cjkLen(text),
        commas: (text.match(/，/g) || []).length,
        colloquial: clusterCount(text, COLLOQUIAL),
        written: clusterCount(text, WRITTEN),
        longAttributive: isLongAttributive(text),
      };
    });
    var nSent = sentences.length;
    var lengths = sentences.map(function (sentence) { return sentence.cjk; });
    var mean = nSent ? total / nSent : 0;
    var variance = 0;
    if (nSent > 1) {
      variance = lengths.reduce(function (sum, value) {
        return sum + (value - mean) * (value - mean);
      }, 0) / nSent;
    }
    var fw = countWords(body, FUNCTION_WORDS);
    var colloqCount = COLLOQUIAL.reduce(function (sum, word) { return sum + (fw[word] || 0); }, 0);
    var writtenCount = WRITTEN.reduce(function (sum, word) { return sum + (fw[word] || 0); }, 0);
    var longCount = sentences.filter(function (sentence) {
      return sentence.longAttributive > 0;
    }).length;

    return {
      body: body,
      cjk: total,
      sentences: sentences,
      nSent: nSent,
      mean: mean,
      std: Math.sqrt(variance),
      shortRatio: nSent
        ? sentences.filter(function (sentence) { return sentence.cjk < 20; }).length / nSent
        : 0,
      commaPer100: total ? (body.match(/，/g) || []).length / total * 100 : 0,
      colloquialPer1000: total ? colloqCount / total * 1000 : 0,
      writtenPer1000: total ? writtenCount / total * 1000 : 0,
      longRatio: nSent ? longCount / nSent : 0,
      longCount: longCount,
    };
  }

  function profileValue(key, path, fallback) {
    if (DATA && Array.isArray(DATA.dimensions)) {
      for (var i = 0; i < DATA.dimensions.length; i += 1) {
        if (DATA.dimensions[i].key === key) {
          var node = DATA.dimensions[i];
          for (var p = 0; p < path.length; p += 1) {
            if (!node || typeof node !== "object") return fallback;
            node = node[path[p]];
          }
          return typeof node === "number" ? node : fallback;
        }
      }
    }
    return fallback;
  }

  function compareMetric(value, baseline) {
    if (!baseline) {
      return { label: value > 0 ? "偏高" : "接近", pct: null };
    }
    var pct = (value - baseline) / baseline * 100;
    if (Math.abs(pct) <= 15) return { label: "接近", pct: pct };
    return { label: pct > 0 ? "偏高" : "偏低", pct: pct };
  }

  function compareText(compare) {
    if (compare.pct === null) return compare.label;
    var sign = compare.pct >= 0 ? "+" : "";
    return compare.label + " " + sign + compare.pct.toFixed(0) + "%";
  }

  function compareClass(compare) {
    if (compare.label === "偏高") return "is-high";
    if (compare.label === "偏低") return "is-low";
    return "is-close";
  }

  function appendHighlighted(container, text, words) {
    if (!words || !words.length) {
      var whole = document.createElement("mark");
      whole.textContent = text;
      container.appendChild(whole);
      return;
    }
    var rest = text;
    while (rest) {
      var bestIndex = -1;
      var bestWord = "";
      words.forEach(function (word) {
        var index = rest.indexOf(word);
        if (index < 0) return;
        if (bestIndex < 0 || index < bestIndex ||
            (index === bestIndex && word.length > bestWord.length)) {
          bestIndex = index;
          bestWord = word;
        }
      });
      if (bestIndex < 0) {
        container.appendChild(document.createTextNode(rest));
        break;
      }
      if (bestIndex > 0) {
        container.appendChild(document.createTextNode(rest.slice(0, bestIndex)));
      }
      var mark = document.createElement("mark");
      mark.textContent = bestWord;
      container.appendChild(mark);
      rest = rest.slice(bestIndex + bestWord.length);
    }
  }

  function pickTryEvidence(analysis) {
    var evidence = [];
    var used = {};
    var sentences = analysis.sentences;

    function add(sentence, label, words) {
      if (!sentence || used[sentence.index]) return false;
      used[sentence.index] = true;
      evidence.push({ sentence: sentence, label: label, words: words || [] });
      return true;
    }

    var byLength = sentences.slice().sort(function (left, right) {
      return right.cjk - left.cjk;
    });
    add(byLength[0], "句长最长", []);

    var bestColloquial = sentences.slice().sort(function (left, right) {
      return (right.colloquial - left.colloquial) || (right.cjk - left.cjk);
    })[0];
    if (bestColloquial && bestColloquial.colloquial > 0) {
      add(bestColloquial, "口语连接词最多", COLLOQUIAL);
    } else {
      var bestComma = sentences.slice().sort(function (left, right) {
        return (right.commas - left.commas) || (right.cjk - left.cjk);
      })[0];
      add(bestComma, "逗号最密", []);
    }

    var longBest = sentences.filter(function (sentence) {
      return sentence.longAttributive > 0;
    }).sort(function (left, right) {
      return right.cjk - left.cjk;
    })[0];
    if (longBest) {
      add(longBest, "长定语命中", ["的"]);
    } else {
      for (var i = 0; i < byLength.length; i += 1) {
        if (add(byLength[i], "次长句", [])) break;
      }
    }

    for (var j = 0; j < byLength.length && evidence.length < 3; j += 1) {
      add(byLength[j], "补充样本", []);
    }
    return evidence.slice(0, 3);
  }

  function makeTryCard(slot, title, value, unit, sub, compare) {
    var card = el("article", "try-card");
    var head = el("header", "try-card-head");
    head.appendChild(el("span", "try-card-index", String(slot).padStart(2, "0")));
    head.appendChild(el("h3", "", title));
    head.appendChild(el(
      "span",
      "try-compare " + compareClass(compare),
      compareText(compare)
    ));
    card.appendChild(head);
    var line = el("div", "try-value");
    line.appendChild(document.createTextNode(value));
    line.appendChild(el("span", "", unit));
    card.appendChild(line);
    card.appendChild(el("p", "try-card-sub", sub));
    return card;
  }

  function renderTryResults(analysis) {
    var cards = $("#try-cards");
    var evidenceList = $("#try-evidence-list");
    var results = $("#try-results");
    if (!cards || !evidenceList || !results) return;

    var profileD1 = profileValue("D1_function_words", ["value", "colloquial", "per_1000"], 13.48);
    var profileD2 = profileValue("D2_sentence_structure", ["value", "long_attributive_sentence_ratio"], 0.192) * 100;
    var profileD3 = profileValue("D3_sentence_rhythm", ["value", "mean_sentence_len"], 27.59);

    cards.textContent = "";
    cards.appendChild(makeTryCard(
      1,
      "虚词与功能词偏好",
      analysis.colloquialPer1000.toFixed(2),
      "次/千字",
      "书面虚词 " + analysis.writtenPer1000.toFixed(2) + " 次/千字 · 示例档案 " + profileD1.toFixed(2),
      compareMetric(analysis.colloquialPer1000, profileD1)
    ));
    cards.appendChild(makeTryCard(
      2,
      "句式结构偏好",
      (analysis.longRatio * 100).toFixed(1) + "%",
      "长定语句占比",
      "长定语句 " + analysis.longCount + " / " + analysis.nSent + " · 示例档案 " + profileD2.toFixed(1) + "%",
      compareMetric(analysis.longRatio * 100, profileD2)
    ));
    cards.appendChild(makeTryCard(
      3,
      "句子节奏",
      analysis.mean.toFixed(1),
      "字/句",
      "标准差 " + analysis.std.toFixed(1) + " · 短句 " + (analysis.shortRatio * 100).toFixed(1) +
        "% · 逗号 " + analysis.commaPer100.toFixed(2) + "/100 字",
      compareMetric(analysis.mean, profileD3)
    ));

    evidenceList.textContent = "";
    pickTryEvidence(analysis).forEach(function (item, index) {
      var row = el("li", "try-evidence-item");
      var head = el("div", "try-evidence-head");
      head.appendChild(el("span", "try-evidence-index", String(index + 1).padStart(2, "0")));
      head.appendChild(el("span", "try-evidence-label", item.label));
      head.appendChild(el("span", "try-evidence-meta", "第 " + item.sentence.index + " 句 · " + item.sentence.cjk + " 字"));
      row.appendChild(head);
      var quote = el("blockquote", "try-evidence-quote");
      appendHighlighted(quote, item.sentence.text, item.words);
      row.appendChild(quote);
      evidenceList.appendChild(row);
    });

    results.hidden = false;
    results.classList.remove("is-visible");
    void results.offsetWidth;
    window.requestAnimationFrame(function () {
      results.classList.add("is-visible");
    });
  }

  function setupTry() {
    var textarea = $("#try-text");
    var run = $("#try-run");
    var sample = $("#try-sample");
    var count = $("#try-count");
    var warning = $("#try-warning");
    var results = $("#try-results");
    if (!textarea || !run || !count) return;

    function updateCount() {
      var value = cjkLen(normalizeInput(textarea.value));
      count.textContent = value + " 字";
      if (value >= TRY_MIN_CJK && warning) warning.hidden = true;
      return value;
    }

    textarea.addEventListener("input", updateCount);
    if (sample) {
      sample.addEventListener("click", function () {
        textarea.value = TRY_SAMPLE;
        updateCount();
        textarea.focus();
      });
    }
    run.addEventListener("click", function () {
      var value = updateCount();
      if (value < TRY_MIN_CJK) {
        if (warning) warning.hidden = false;
        if (results) {
          results.hidden = true;
          results.classList.remove("is-visible");
        }
        return;
      }
      if (warning) warning.hidden = true;
      renderTryResults(analyzeText(textarea.value));
    });
    updateCount();
  }

  /* ------------------------------------------------------------ dashboard */

  function renderDashboard() {
    var meta = DATA.meta || {};
    var totals = DATA.totals;
    var version = meta.profile_version_label || "v1";
    var confirmed = DATA.dimensions.filter(function (dimension) {
      return dimension.status === "confirmed";
    }).length;

    setText("stat-docs", String(totals.documents));
    setText("stat-chars", numberFormat.format(totals.cjk_chars));
    setText("stat-sentences", numberFormat.format(totals.sentences));
    setText("stat-version", version);
    setText("stat-confirmed", String(confirmed));

    renderMetricLedger();
    renderThoughts();
    setText("style-dossier", styleDossier());
  }

  function renderMetricLedger() {
    var list = $("#metric-ledger");
    if (!list) return;
    list.textContent = "";

    DATA.dimensions.forEach(function (dimension) {
      var primary = dimension.primary || {};
      var item = el("li");

      item.appendChild(el("span", "m-name", dimension.name));

      var value = el("span", "m-value");
      value.appendChild(document.createTextNode(primary.display || "—"));
      var unit = primary.unit || "";
      value.appendChild(el("small", /^[%％]/.test(unit) ? "is-tight" : "", unit));
      item.appendChild(value);

      var stability = el("span", "m-stab level-" + levelClass(primary.level));
      stability.appendChild(document.createTextNode("稳定 " + (primary.level || "—")));
      stability.appendChild(el(
        "small",
        "",
        "CV " + (primary.cv === null || primary.cv === undefined ? "—" : Number(primary.cv).toFixed(3))
      ));
      item.appendChild(stability);

      list.appendChild(item);
    });
  }

  // 思想画像：五个反复出现、且有原文判断的议题。语言指标不参与人物定义。
  // 思想画像：五个反复出现、且有原文判断的议题。语言指标不参与人物定义。
  var THOUGHT_PORTRAIT = [
    {
      id: "rule",
      title: "规则与默认做法",
      line: "他把秩序寄望于一个能被看见的默认做法，而不是一次整顿。",
      source: "《夜跑的人》"
    },
    {
      id: "price",
      title: "时间的价格",
      line: "规则缺位时，时间会被标价；排队、代取、加钱买快，算的是同一笔账。",
      source: "《快递站的午后》"
    },
    {
      id: "information",
      title: "信息的对称",
      line: "选择太多时，决定往往不是被说服，而是被信息差推着走。",
      source: "《社团招新的传单》"
    },
    {
      id: "commons",
      title: "公共资源的分配",
      line: "资源够用时人才有余地讲风度；先补资源，再谈自觉。",
      source: "《自习室的插座》《教学楼的空调》"
    },
    {
      id: "procedure",
      title: "流程与责任",
      line: "投票如果只剩一个数字，讨论只是被往后推了一步。",
      source: "《群聊里的投票》"
    }
  ];

  window.YUCANG_THOUGHT_PORTRAIT = THOUGHT_PORTRAIT;

  function renderThoughts() {
    var box = document.getElementById("mast-verdict");
    if (!box) return;
    box.textContent = "";
    THOUGHT_PORTRAIT.forEach(function (topic) {
      var line = el("p", "", topic.line);
      line.setAttribute("data-topic", topic.id);
      line.title = topic.source;
      box.appendChild(line);
    });
  }

  function styleDossier() {
    var dims = DATA.dimensions || [];
    if (dims.length < 3) return "—";

    var words = dims[0];
    var structure = dims[1];
    var rhythm = dims[2];
    var wordsPrimary = words.primary || {};
    var structurePrimary = structure.primary || {};
    var rhythmPrimary = rhythm.primary || {};

    function secondaryOf(dimension, keyword) {
      var list = dimension.secondary || [];
      for (var i = 0; i < list.length; i += 1) {
        if ((list[i].label || "").indexOf(keyword) === 0) return list[i];
      }
      return null;
    }

    var written = secondaryOf(words, "书面虚词");
    var comma = secondaryOf(rhythm, "逗号");

    var coverage = DATA.unlock || {};
    var shortNames = {
      "用词层级与语体": "用词",
      "词汇丰富度": "词汇",
      "篇章衔接方式": "衔接",
      "人称立场": "人称",
      "情态与评价强度": "情态"
    };
    var locked = [];
    (coverage.segments || []).forEach(function (segment) {
      if (!segment.unlocked) locked.push(shortNames[segment.name] || segment.name);
    });

    var structureClause = structure.status === "rejected"
      ? "长定语占 " + structurePrimary.display + "%，他判了「不太认同」——规则把绵长读成堆叠，却也点出他的惯性：修饰先行，主干后置。"
      : "长定语占 " + structurePrimary.display + "%，这一项还没校准。";

    var coverageClause = locked.length
      ? "8 维里立住 " + (coverage.unlocked || 0) + " 项，" + locked.join("、") + "还空着。"
      : "8 维已经全部立住。";

    return "他靠口语连接词推进：每千字 " + wordsPrimary.display + " 次，书面虚词 " +
      (written ? written.value.replace(/\.0$/, "") : "0") + " 次；平均 " +
      rhythmPrimary.display + " 字一句、每百字 " + (comma ? comma.value : "—") +
      " 个逗号，习惯把一个判断铺开讲透，而不是用短句砸节奏。" +
      structureClause + coverageClause +
      DATA.totals.documents + " 篇、" + numberFormat.format(DATA.totals.cjk_chars) + " 字够看方向，不够下结论。";
  }

  function renderDemoPath() {
    var docs = DATA && DATA.totals ? DATA.totals.documents : 0;
    var cards = processCards();
    setText("path-docs", numberFormat.format(docs));
    setText("path-diags", String(diagnosisRecords().length));
    setText("path-traces", String(document.querySelectorAll(".compare-trace").length));
    setText("path-cards", String(cards.length));

    var link = $("#path-card-link");
    if (!link) return;
    if (!cards.length) {
      link.hidden = true;
      return;
    }
    link.href = cards[0].href || ("../exports/" + (cards[0].file || ""));
    link.textContent = "打开最近过程卡 · " + formatDate(cards[0].date) + " →";
  }

  function setupDashboardProcess() {
    var link = $("#dash-process");
    if (!link) return;
    var cards = processCards();
    if (!cards.length) {
      link.hidden = true;
      return;
    }
    var card = cards[0];
    link.href = card.href || card.file || "#";
    link.textContent = "打开最近过程卡 ↗";
    link.title = (card.title || "过程卡") + " · " + formatDate(card.date);
    link.hidden = false;
  }

  function setupMastLinks() {
    document.querySelectorAll(".mast-quiet").forEach(function (link) {
      var href = link.getAttribute("href") || "";
      if (href.charAt(0) !== "#") return;
      link.addEventListener("click", function (event) {
        var target = document.getElementById(href.slice(1));
        if (!target || target.hidden) return;
        event.preventDefault();
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    });
  }

  /* ------------------------------------------------------------ comparison */

  function compareLabelClass(label) {
    if (label === "你的原句") return "is-original";
    if (label === "你改写") return "is-rewrite";
    return "is-ai";
  }

  function renderCompare() {
    var grid = $("#compare-grid");
    if (!grid) return;

    setText("compare-q-id", COMPARISON.question.id);
    setText("compare-q-topic", COMPARISON.question.topic);
    setText("compare-q-meta", COMPARISON.question.meta);

    var traceItems = [];

    function traceReadout(item) {
      return "《快递站的午后》 · char_offset " + item.offset +
        " · 原句：“" + item.quote + "”" + (item.note ? " · " + item.note : "");
    }

    function focusTrace(item) {
      traceItems.forEach(function (entry) {
        entry.el.classList.toggle("is-active", entry === item);
      });
      setText("compare-readout", traceReadout(item));
      if (item.el.scrollIntoView) {
        item.el.scrollIntoView({ block: "center", behavior: "smooth" });
      }
      item.el.focus({ preventScroll: true });
    }

    function renderTemplate() {
      var column = el("article", "compare-col is-template");
      var head = el("header", "compare-col-head");
      var title = el("div", "compare-col-title");
      title.appendChild(el("h3", "", COMPARISON.template.title));
      title.appendChild(el("p", "", COMPARISON.template.tag));
      head.appendChild(title);
      column.appendChild(head);

      var body = el("div", "compare-col-body");
      COMPARISON.template.paragraphs.forEach(function (text) {
        body.appendChild(el("p", "compare-paragraph", text));
      });
      column.appendChild(body);
      column.appendChild(el("p", "compare-col-note", COMPARISON.template.note));
      return column;
    }

    function renderAsset() {
      var column = el("article", "compare-col is-asset");
      var head = el("header", "compare-col-head");
      var title = el("div", "compare-col-title");
      title.appendChild(el("h3", "", COMPARISON.asset.title));
      title.appendChild(el("p", "", COMPARISON.asset.tag));
      head.appendChild(title);
      column.appendChild(head);

      var body = el("div", "compare-col-body");
      COMPARISON.asset.paragraphs.forEach(function (paragraph) {
        var block = el("div", "compare-paragraph-block");
        block.appendChild(el(
          "span",
          "compare-label " + compareLabelClass(paragraph.label),
          paragraph.label
        ));
        var text = el("p", "compare-paragraph");
        paragraph.parts.forEach(function (part) {
          if (!part.trace) {
            text.appendChild(document.createTextNode(part.text));
            return;
          }
          var trace = el("span", "compare-trace");
          trace.appendChild(el("span", "compare-trace-no", String(traceItems.length + 1)));
          trace.appendChild(document.createTextNode(part.text));
          trace.tabIndex = 0;
          trace.setAttribute("role", "button");
          trace.dataset.offset = String(part.trace.offset);
          trace.title = "《快递站的午后》 · char_offset " + part.trace.offset;
          var item = {
            offset: part.trace.offset,
            quote: part.trace.quote,
            note: part.trace.note,
            el: trace,
          };
          traceItems.push(item);
          trace.addEventListener("click", function () { focusTrace(item); });
          trace.addEventListener("keydown", function (event) {
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              focusTrace(item);
            }
          });
          text.appendChild(trace);
        });
        block.appendChild(text);
        body.appendChild(block);
      });
      column.appendChild(body);
      column.appendChild(el("p", "compare-col-note", COMPARISON.asset.note));
      return column;
    }

    grid.textContent = "";
    grid.appendChild(renderTemplate());
    grid.appendChild(renderAsset());

    var indexBox = $("#trace-index");
    if (!indexBox) return;
    indexBox.textContent = "";
    indexBox.appendChild(el("span", "trace-index-label", traceItems.length + " 处证据 · 点击定位"));
    traceItems.forEach(function (item, index) {
      var chip = el("button", "trace-chip");
      chip.type = "button";
      chip.appendChild(el("span", "trace-chip-no", String(index + 1).padStart(2, "0")));
      chip.appendChild(el("span", "trace-chip-offset", "offset " + item.offset));
      var shortQuote = item.quote.length > 16 ? item.quote.slice(0, 16) + "…" : item.quote;
      chip.appendChild(el("span", "trace-chip-quote", shortQuote));
      chip.title = "《快递站的午后》 · " + item.quote;
      chip.addEventListener("click", function () { focusTrace(item); });
      indexBox.appendChild(chip);
    });
  }

  /* ------------------------------------------------------------ builder */

  var builderDocs = [];
  var builderSeq = 0;

  function todayValue() {
    var now = new Date();
    var month = String(now.getMonth() + 1).padStart(2, "0");
    var day = String(now.getDate()).padStart(2, "0");
    return now.getFullYear() + "-" + month + "-" + day;
  }

  function builderAddDoc(title, date, text) {
    if (builderDocs.length >= 5) return null;
    var doc = {
      id: ++builderSeq,
      title: title || "",
      date: date || todayValue(),
      text: text || "",
    };
    builderDocs.push(doc);
    return doc;
  }

  function builderDocTitle(doc, index) {
    return doc.title && doc.title.trim() ? doc.title.trim() : "未命名第 " + index + " 篇";
  }

  function builderDirty() {
    var result = $("#builder-result");
    if (!result || result.hidden) return;
    var stale = $(".builder-stale", result);
    if (stale) stale.hidden = false;
    result.classList.add("is-stale");
  }

  function updateBuilderToolbar() {
    var add = $("#builder-add");
    var count = $("#builder-count");
    var exportBtn = $("#builder-export");
    if (add) {
      add.disabled = builderDocs.length >= 5;
      add.title = add.disabled ? "最多 5 篇" : "";
    }
    if (count) count.textContent = builderDocs.length + " 篇 / 2–5 篇";
    if (exportBtn) {
      exportBtn.disabled = !builderDocs.some(function (doc) {
        return cjkLen(normalizeInput(doc.text)) > 0;
      });
    }
  }

  function renderBuilderDocs() {
    var list = $("#builder-doc-list");
    if (!list) return;
    list.textContent = "";

    builderDocs.forEach(function (doc, index) {
      var row = el("div", "builder-doc");
      row.dataset.id = String(doc.id);

      var head = el("div", "builder-doc-head");
      head.appendChild(el("span", "builder-doc-index", String(index + 1).padStart(2, "0")));

      var title = el("input", "builder-title");
      title.type = "text";
      title.placeholder = "标题，例如：快递站的午后";
      title.value = doc.title;
      head.appendChild(title);

      var date = el("input", "builder-date");
      date.type = "date";
      date.value = doc.date;
      head.appendChild(date);

      var count = el("span", "builder-doc-count", cjkLen(normalizeInput(doc.text)) + " 字");
      head.appendChild(count);

      var remove = el("button", "builder-remove", "删除");
      remove.type = "button";
      remove.disabled = builderDocs.length <= 2;
      remove.title = remove.disabled ? "至少保留 2 篇" : "删除这一篇";
      head.appendChild(remove);
      row.appendChild(head);

      var area = el("textarea", "builder-text");
      area.rows = 4;
      area.placeholder = "粘贴一篇 300 字以上的中文写作。";
      area.value = doc.text;
      row.appendChild(area);

      title.addEventListener("input", function () {
        doc.title = title.value;
      });
      date.addEventListener("input", function () {
        doc.date = date.value;
      });
      area.addEventListener("input", function () {
        doc.text = area.value;
        count.textContent = cjkLen(normalizeInput(doc.text)) + " 字";
        updateBuilderToolbar();
        builderDirty();
      });
      remove.addEventListener("click", function () {
        if (builderDocs.length <= 2) return;
        builderDocs = builderDocs.filter(function (item) {
          return item.id !== doc.id;
        });
        renderBuilderDocs();
        updateBuilderToolbar();
        builderDirty();
      });

      list.appendChild(row);
    });
    updateBuilderToolbar();
  }

  function crossStats(values) {
    if (!values.length) {
      return { mean: 0, cv: null, stability: "—", conclusion: "insufficient" };
    }
    var mean = values.reduce(function (sum, value) { return sum + value; }, 0) / values.length;
    if (values.length < 2) {
      return { mean: mean, cv: null, stability: "不给结论", conclusion: "insufficient" };
    }
    var variance = values.reduce(function (sum, value) {
      return sum + (value - mean) * (value - mean);
    }, 0) / values.length;
    var cv = mean > 0 ? Math.sqrt(variance) / mean : null;
    var stability = cv === null
      ? "—"
      : (cv < 0.30 ? "高" : (cv <= 0.60 ? "中" : "低"));
    return { mean: mean, cv: cv, stability: stability, conclusion: "ok" };
  }

  function builderMetrics(analysis) {
    return {
      D1: analysis.colloquialPer1000,
      D2: analysis.longRatio * 100,
      D3: analysis.mean,
    };
  }

  function builderEvidence(items, kind) {
    var candidates = [];
    items.forEach(function (item) {
      item.analysis.sentences.forEach(function (sentence) {
        var score = -1;
        var label = "";
        if (kind === "D1") {
          if (sentence.colloquial > 0) {
            score = sentence.colloquial * 1000 + sentence.cjk;
            label = "口语连接词最多";
          } else {
            score = sentence.commas * 100 + sentence.cjk;
            label = "逗号较密";
          }
        } else if (kind === "D2") {
          if (sentence.longAttributive > 0) {
            score = sentence.longAttributive * 1000 + sentence.cjk;
            label = "长定语命中";
          } else {
            score = sentence.cjk;
            label = "句长最长";
          }
        } else {
          score = sentence.cjk;
          label = "句长最长";
        }
        candidates.push({ item: item, sentence: sentence, score: score, label: label });
      });
    });
    candidates.sort(function (left, right) { return right.score - left.score; });
    var best = candidates[0];
    if (!best) return null;
    return {
      docIndex: best.item.index,
      docTitle: builderDocTitle(best.item.doc, best.item.index),
      sentence: best.sentence.text,
      label: best.label,
      sentenceIndex: best.sentence.index,
    };
  }

  function builderBundle() {
    var items = builderDocs.map(function (doc, index) {
      var analysis = analyzeText(doc.text);
      return {
        index: index + 1,
        doc: doc,
        analysis: analysis,
        cjk: analysis.cjk,
        valid: analysis.cjk >= TRY_MIN_CJK,
        metrics: builderMetrics(analysis),
      };
    });
    var valid = items.filter(function (item) { return item.valid; });
    var stats = {
      D1: crossStats(valid.map(function (item) { return item.metrics.D1; })),
      D2: crossStats(valid.map(function (item) { return item.metrics.D2; })),
      D3: crossStats(valid.map(function (item) { return item.metrics.D3; })),
    };
    var conclusion = valid.length < 2
      ? "insufficient"
      : (valid.length < 5 ? "provisional" : "temporary");
    return {
      items: items,
      valid: valid,
      stats: stats,
      conclusion: conclusion,
      totalCjk: items.reduce(function (sum, item) { return sum + item.cjk; }, 0),
    };
  }

  function builderConclusionText(bundle) {
    if (!bundle.valid.length) {
      return "还没有有效样本：每篇至少 300 字，且至少 2 篇，才可能形成临时档案。";
    }
    if (bundle.valid.length < 2) {
      return "篇数不足：只有 " + bundle.valid.length +
        " 篇有效样本（共 " + numberFormat.format(bundle.totalCjk) +
        " 字）。至少 2 篇才计算跨篇 CV；当前不给稳定度结论。";
    }
    if (bundle.valid.length < 5) {
      return "临时参考：" + bundle.valid.length + " 篇有效（共 " +
        numberFormat.format(bundle.totalCjk) +
        " 字）。不足 5 篇，稳定度只作方向，不给最终结论。";
    }
    return "临时档案：5 篇有效（共 " + numberFormat.format(bundle.totalCjk) +
      " 字）。关闭浏览器后不保留，请导出 profile.json。";
  }

  function builderMetricCard(slot, name, unit, stat, evidence) {
    var card = el("article", "builder-metric");
    var head = el("header", "builder-metric-head");
    head.appendChild(el("span", "builder-metric-index", String(slot).padStart(2, "0")));
    head.appendChild(el("h4", "", name));
    head.appendChild(el(
      "span",
      "builder-stability level-" + levelClass(stat.stability),
      "稳定度 " + stat.stability
    ));
    card.appendChild(head);

    var value = el("div", "builder-metric-value");
    value.appendChild(document.createTextNode(
      slot === 2 ? stat.mean.toFixed(1) : stat.mean.toFixed(2)
    ));
    value.appendChild(el("span", "", unit));
    card.appendChild(value);

    card.appendChild(el(
      "p",
      "builder-metric-meta",
      stat.cv === null
        ? "CV — · 篇数不足"
        : "CV " + stat.cv.toFixed(3) + " · " + (stat.stability === "高" ? "跨篇波动小" : "跨篇波动可见")
    ));

    if (evidence) {
      var quote = el("p", "builder-evidence");
      quote.appendChild(el("span", "builder-evidence-label", "证据 · " + evidence.label));
      quote.appendChild(document.createTextNode("第 " + evidence.docIndex + " 篇 · 第 " +
        evidence.sentenceIndex + " 句：“" + evidence.sentence + "”"));
      card.appendChild(quote);
    }
    return card;
  }

  function renderBuilderResult() {
    var result = $("#builder-result");
    if (!result) return;
    var bundle = builderBundle();
    result.textContent = "";
    result.hidden = false;
    result.classList.remove("is-stale");

    var head = el("div", "builder-result-head");
    head.appendChild(el("span", "builder-badge", "临时档案 · 仅本机"));
    head.appendChild(el("h3", "", "临时档案预览"));
    result.appendChild(head);

    var hasText = bundle.items.some(function (item) { return item.cjk > 0; });
    if (!hasText) {
      var empty = el("div", "builder-empty");
      empty.appendChild(el("p", "builder-empty-title", "还没有可分析的文字"));
      empty.appendChild(el(
        "p",
        "builder-empty-text",
        "至少填入 2 篇、每篇 300 字以上，再点“生成临时档案”。也可以先填入示例看一遍流程。"
      ));
      var fillBtn = el("button", "builder-btn", "填入 3 篇示例");
      fillBtn.type = "button";
      fillBtn.addEventListener("click", function () {
        builderDocs = [];
        BUILDER_SAMPLES.forEach(function (sample) {
          builderAddDoc(sample.title, todayValue(), sample.text);
        });
        renderBuilderDocs();
        renderBuilderResult();
      });
      empty.appendChild(fillBtn);
      result.appendChild(empty);
      return;
    }

    var status = el("p", "builder-status " + (
      bundle.conclusion === "insufficient"
        ? "is-warning"
        : (bundle.conclusion === "provisional" ? "is-caution" : "is-ok")
    ), builderConclusionText(bundle));
    result.appendChild(status);

    var invalid = bundle.items.filter(function (item) { return !item.valid; });
    if (invalid.length) {
      invalid.forEach(function (item) {
        if (!item.cjk) return;
        result.appendChild(el(
          "p",
          "builder-invalid",
          "第 " + item.index + " 篇《" + builderDocTitle(item.doc, item.index) + "》只有 " +
            item.cjk + " 字，低于 300 字，未计入跨篇统计。"
        ));
      });
    }

    var table = el("div", "builder-table");
    var tableHead = el("div", "builder-table-row is-head");
    ["篇目", "字数", "D1", "D2", "D3"].forEach(function (label) {
      tableHead.appendChild(el("span", "", label));
    });
    table.appendChild(tableHead);
    bundle.items.forEach(function (item) {
      var row = el("div", "builder-table-row" + (item.valid ? "" : " is-invalid"));
      row.appendChild(el("span", "", builderDocTitle(item.doc, item.index)));
      row.appendChild(el("span", "", String(item.cjk)));
      row.appendChild(el("span", "", item.metrics.D1.toFixed(2)));
      row.appendChild(el("span", "", item.metrics.D2.toFixed(1) + "%"));
      row.appendChild(el("span", "", item.metrics.D3.toFixed(1)));
      table.appendChild(row);
    });
    result.appendChild(table);

    var cards = el("div", "builder-metrics");
    cards.appendChild(builderMetricCard(1, "虚词与功能词偏好", "次/千字", bundle.stats.D1,
      builderEvidence(bundle.valid, "D1")));
    cards.appendChild(builderMetricCard(2, "句式结构偏好", "% 长定语句", bundle.stats.D2,
      builderEvidence(bundle.valid, "D2")));
    cards.appendChild(builderMetricCard(3, "句子节奏", "字/句", bundle.stats.D3,
      builderEvidence(bundle.valid, "D3")));
    result.appendChild(cards);

    var actions = el("div", "builder-result-actions");
    var exportBtn = el("button", "builder-export is-inline", "下载 profile.json");
    exportBtn.type = "button";
    exportBtn.addEventListener("click", exportBuilderProfile);
    actions.appendChild(exportBtn);
    actions.appendChild(el(
      "span",
      "builder-local",
      "不上传、不联网；临时档案关闭浏览器后丢失。"
    ));
    result.appendChild(actions);

    var stale = el("p", "builder-stale", "内容有改动，点“生成临时档案”更新。");
    stale.hidden = true;
    result.appendChild(stale);
  }

  function exportBuilderProfile() {
    var bundle = builderBundle();
    var payload = {
      schema: "yucang.profile.temp.v1",
      generated_at: new Date().toISOString(),
      mode: "browser-temp",
      storage: "local-only",
      conclusion: bundle.conclusion,
      note: "临时档案：只存在于本机浏览器，未上传、未联网、未调用模型。篇数不足时不给稳定度结论。",
      thresholds: {
        min_cjk_per_doc: TRY_MIN_CJK,
        min_documents_for_cv: 2,
        profile_min_documents: 5,
        cv: { high: 0.30, medium: 0.60 },
      },
      totals: {
        documents: bundle.items.length,
        valid_documents: bundle.valid.length,
        cjk_chars: bundle.totalCjk,
      },
      documents: bundle.items.map(function (item) {
        return {
          index: item.index,
          title: builderDocTitle(item.doc, item.index),
          date: item.doc.date,
          cjk_chars: item.cjk,
          valid: item.valid,
          metrics: {
            D1_function_words_per_1000: Number(item.metrics.D1.toFixed(2)),
            D2_long_attributive_ratio: Number((item.metrics.D2 / 100).toFixed(4)),
            D3_mean_sentence_len: Number(item.metrics.D3.toFixed(2)),
          },
        };
      }),
      summary: {
        D1_function_words: {
          mean_per_1000: Number(bundle.stats.D1.mean.toFixed(2)),
          cv: bundle.stats.D1.cv === null ? null : Number(bundle.stats.D1.cv.toFixed(3)),
          stability: bundle.stats.D1.stability,
        },
        D2_sentence_structure: {
          mean_long_attributive_ratio: Number((bundle.stats.D2.mean / 100).toFixed(4)),
          cv: bundle.stats.D2.cv === null ? null : Number(bundle.stats.D2.cv.toFixed(3)),
          stability: bundle.stats.D2.stability,
        },
        D3_sentence_rhythm: {
          mean_sentence_len: Number(bundle.stats.D3.mean.toFixed(2)),
          cv: bundle.stats.D3.cv === null ? null : Number(bundle.stats.D3.cv.toFixed(3)),
          stability: bundle.stats.D3.stability,
        },
      },
      evidence: {
        D1: builderEvidence(bundle.valid, "D1"),
        D2: builderEvidence(bundle.valid, "D2"),
        D3: builderEvidence(bundle.valid, "D3"),
      },
    };

    var blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = "profile.json";
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  function setupBuilder() {
    var list = $("#builder-doc-list");
    if (!list) return;

    if (!builderDocs.length) {
      builderAddDoc("", todayValue(), "");
      builderAddDoc("", todayValue(), "");
    }
    renderBuilderDocs();

    var add = $("#builder-add");
    if (add) {
      add.addEventListener("click", function () {
        if (builderDocs.length >= 5) return;
        builderAddDoc("", todayValue(), "");
        renderBuilderDocs();
        builderDirty();
      });
    }

    var fill = $("#builder-fill");
    if (fill) {
      fill.addEventListener("click", function () {
        builderDocs = [];
        BUILDER_SAMPLES.forEach(function (sample) {
          builderAddDoc(sample.title, todayValue(), sample.text);
        });
        renderBuilderDocs();
        builderDirty();
      });
    }

    var run = $("#builder-run");
    if (run) run.addEventListener("click", renderBuilderResult);

    var exportBtn = $("#builder-export");
    if (exportBtn) exportBtn.addEventListener("click", exportBuilderProfile);
  }

  function $(selector, root) {
    return (root || document).querySelector(selector);
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function setText(id, value) {
    var node = document.getElementById(id);
    if (node) node.textContent = value;
  }

  function formatDate(value) {
    if (!value) return "—";
    var datePart = String(value).split(" ")[0].split("T")[0];
    var parts = datePart.split("-");
    if (parts.length !== 3) return datePart;
    return parts[0] + "." + parts[1] + "." + parts[2];
  }

  function levelClass(level) {
    if (level === "高") return "high";
    if (level === "中") return "medium";
    if (level === "低") return "low";
    return "na";
  }

  function levelChip(level, prefix) {
    var chip = el("span", "chip level-" + levelClass(level));
    chip.appendChild(el("span", "chip-dot"));
    chip.appendChild(document.createTextNode(prefix + " " + (level || "—")));
    return chip;
  }

  function storageKey() {
    var mode = (DATA && DATA.meta && DATA.meta.mode) || window.YUCANG_MODE || "personal";
    return STORAGE_PREFIX + ":" + mode;
  }

  function loadVerdicts() {
    try {
      var raw = window.localStorage.getItem(storageKey());
      var parsed = raw ? JSON.parse(raw) : {};
      return parsed && typeof parsed === "object" ? parsed : {};
    } catch (error) {
      return {};
    }
  }

  function saveVerdicts(verdicts) {
    try {
      window.localStorage.setItem(storageKey(), JSON.stringify(verdicts));
      return true;
    } catch (error) {
      return false;
    }
  }

  function isApplied(dimension, item) {
    if (!item) return false;
    var note = item.note || "";
    var appliedNote = dimension.user_note || "";
    if (note !== appliedNote) return false;
    if (dimension.status === "confirmed" && item.value === "like") return true;
    if (dimension.status === "rejected" && item.value === "unlike") return true;
    return false;
  }

  function effectiveVerdicts() {
    var verdicts = loadVerdicts();
    var out = {};
    DATA.dimensions.forEach(function (dimension) {
      var item = verdicts[dimension.key];
      if (!item) return;
      if (item.value !== "like" && item.value !== "unlike") return;
      if (isApplied(dimension, item)) return;
      out[dimension.key] = item;
    });
    return out;
  }

  function draftCount() {
    return Object.keys(effectiveVerdicts()).length;
  }

  function refreshExportCount() {
    var count = draftCount();
    var badge = $("#export-count");
    var button = $("#export-confirm");
    if (badge) badge.textContent = String(count);
    if (button) {
      button.disabled = count === 0;
      button.title = count ? "导出当前待应用的修订" : "先确认至少一条特征";
    }
    return count;
  }

  function buildConfirmPayload() {
    var verdicts = effectiveVerdicts();
    var confirmations = [];
    DATA.dimensions.forEach(function (dimension) {
      var item = verdicts[dimension.key];
      if (!item || (item.value !== "like" && item.value !== "unlike")) return;
      confirmations.push({
        id: dimension.key,
        feature: dimension.name,
        verdict: item.value,
        revised_at: item.at || new Date().toISOString(),
        user_note: item.note || "",
      });
    });
    return {
      schema: "yucang.confirm.v1",
      exported_at: new Date().toISOString(),
      profile_mode: (DATA.meta && DATA.meta.mode) || window.YUCANG_MODE || "personal",
      profile_version: (DATA.meta && DATA.meta.profile_version_label) || "v1",
      profile_generated_at: DATA.meta ? DATA.meta.generated_at : null,
      confirmations: confirmations,
    };
  }

  function exportConfirmJson() {
    var payload = buildConfirmPayload();
    if (!payload.confirmations.length) {
      refreshExportCount();
      return;
    }
    window.YUCANG_LAST_EXPORT = payload;
    var blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = "confirm.json";
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  function questionRecords() {
    var raw = window.YUCANG_QUESTIONS;
    var questions = Array.isArray(raw)
      ? raw
      : (raw && Array.isArray(raw.questions) ? raw.questions : []);
    return questions.filter(function (question) {
      return !question.status || question.status === "active";
    });
  }

  function difficultyRank(value) {
    if (value === "低") return 0;
    if (value === "中") return 1;
    if (value === "高") return 2;
    return 3;
  }

  var questionFilter = "all";
  var questionFiltersBound = false;

  function renderQuestionList() {
    var list = $("#question-list");
    var empty = $("#question-empty");
    var note = $("#questions-note");
    if (!list) return;

    var all = questionRecords();
    var questions = all.filter(function (question) {
      return questionFilter === "all" ||
        (Array.isArray(question.genres) && question.genres.indexOf(questionFilter) !== -1);
    });
    questions.sort(function (left, right) {
      var diff = difficultyRank(left.difficulty) - difficultyRank(right.difficulty);
      if (diff !== 0) return diff;
      return String(left.id || "").localeCompare(String(right.id || ""));
    });

    list.textContent = "";
    if (!questions.length) {
      if (empty) {
        empty.hidden = false;
        empty.textContent = window.YUCANG_QUESTIONS
          ? "这个文体下暂时没有题目，切回“全部”看看。"
          : "题库数据未加载：找不到 questions-demo.js，请把它与本页放在同一目录。";
      }
      if (note) note.textContent = "0 道";
      return;
    }
    if (empty) empty.hidden = true;
    if (note) {
      note.textContent = (questionFilter === "all" ? "全部 " + all.length : questionFilter + " · " + questions.length) +
        " 道 · 每周更新，按弱项推荐";
    }

    questions.forEach(function (question) {
      var card = el("details", "question-card");
      var summary = el("summary", "question-summary");
      summary.appendChild(el("span", "question-id", question.id || "—"));

      var main = el("span", "question-main");
      main.appendChild(el("span", "question-topic", question.topic || "未命名题目"));
      var tags = el("span", "question-tags");
      (question.genres || []).forEach(function (genre) {
        tags.appendChild(el("span", "question-tag", genre));
      });
      if (question.difficulty) {
        tags.appendChild(el("span", "question-tag is-difficulty", "难度 " + question.difficulty));
      }
      main.appendChild(tags);
      summary.appendChild(main);
      card.appendChild(summary);

      var body = el("div", "question-body");
      body.appendChild(el("p", "question-background", question.background || ""));

      body.appendChild(el("h4", "question-subtitle", "可写的三个角度"));
      var angles = el("ol", "question-angles");
      (question.angles || []).forEach(function (angle) {
        angles.appendChild(el("li", "", angle));
      });
      body.appendChild(angles);

      body.appendChild(el("h4", "question-subtitle", "容易踩的逻辑坑"));
      var pitfalls = el("ul", "question-pitfalls");
      (question.pitfalls || []).forEach(function (pitfall) {
        pitfalls.appendChild(el("li", "", pitfall));
      });
      body.appendChild(pitfalls);

      body.appendChild(el(
        "p",
        "question-meta",
        [question.source, question.date].filter(Boolean).join(" · ")
      ));
      card.appendChild(body);
      list.appendChild(card);
    });
  }

  function renderQuestions() {
    if (!questionFiltersBound) {
      document.querySelectorAll(".question-filter").forEach(function (button) {
        button.addEventListener("click", function () {
          questionFilter = button.dataset.genre || "all";
          document.querySelectorAll(".question-filter").forEach(function (node) {
            node.classList.toggle("is-active", node === button);
          });
          renderQuestionList();
        });
      });
      questionFiltersBound = true;
    }
    renderQuestionList();
  }

  function refreshGuide() {
    var mode = (DATA && DATA.meta && DATA.meta.mode) || window.YUCANG_MODE || "personal";
    var totals = DATA && DATA.totals;
    var corpus = totals
      ? totals.documents + " 篇 / " + numberFormat.format(totals.cjk_chars) + " 字"
      : "真实语料";
    setText(
      "guide-truth",
      mode === "demo"
        ? "真实计算：三项 P0 / 漂移 · 虚构示例：语料、训练记录、过程卡"
        : "真实语料：" + corpus + " · 三项 P0 / 漂移 · 训练记录与过程卡为示例"
    );
  }

  function renderUnlock(unlock) {
    setText("unlock-count", unlock.unlocked);

    var meter = $("#unlock-meter");
    unlock.segments.forEach(function (segment) {
      var bar = el("span");
      if (segment.unlocked) bar.classList.add("is-on");
      bar.title = String(segment.slot).padStart(2, "0") + " " + segment.name + " · " + segment.status;
      meter.appendChild(bar);
    });

    var list = $("#dimension-list");
    unlock.segments.forEach(function (segment) {
      var item = el("li", "dimension " + (segment.unlocked ? "is-on" : "is-locked"));
      item.appendChild(el("span", "dimension-slot", String(segment.slot).padStart(2, "0")));
      item.appendChild(el("span", "dimension-name", segment.name));
      item.appendChild(el("span", "dimension-status", segment.status));
      if (!segment.unlocked && segment.reason) item.title = segment.reason;
      list.appendChild(item);
    });

    var next = unlock.next_unlock;
    if (next) {
      setText(
        "unlock-note",
        "下一维（第 " + next.slot + " 维）" + next.name + "：再写 " + next.more + " 篇" +
          (next.reason === "MVP 未覆盖" ? " · 规划中" : "")
      );
    } else {
      setText("unlock-note", "全部 8 维已解锁。");
    }
  }

  function renderMetric(dimension) {
    var pane = el("div", "metric-pane");
    var value = el("div", "metric-value");
    value.appendChild(document.createTextNode(dimension.primary.display));
    value.appendChild(el("span", "metric-unit", dimension.primary.unit));
    pane.appendChild(value);
    pane.appendChild(el("p", "metric-label", dimension.primary.label));

    var meta = el("p", "metric-meta");
    var cv = dimension.primary.cv === null || dimension.primary.cv === undefined
      ? "—"
      : Number(dimension.primary.cv).toFixed(3);
    meta.textContent = dimension.insufficient
      ? "样本不足 · " + (dimension.suggestion || "再写几篇")
      : "CV " + cv + " · " + DATA.totals.documents + " 篇 / " + numberFormat.format(DATA.totals.cjk_chars) + " 字";
    pane.appendChild(meta);

    var secondary = el("div", "secondary");
    dimension.secondary.forEach(function (item) {
      var box = el("div", "secondary-item");
      box.appendChild(el("div", "secondary-label", item.label));
      var line = el("div", "secondary-value");
      line.appendChild(document.createTextNode(item.value));
      if (item.unit) line.appendChild(el("span", "secondary-unit", item.unit));
      box.appendChild(line);
      if (item.level || item.note) {
        box.appendChild(el(
          "div",
          "secondary-level",
          [item.level, item.note].filter(Boolean).join(" · ")
        ));
      }
      secondary.appendChild(box);
    });
    pane.appendChild(secondary);

    if (dimension.confidence_rationale) {
      pane.appendChild(el("p", "card-rationale", "置信理由：" + dimension.confidence_rationale));
    }
    return pane;
  }

  function renderEvidence(dimension) {
    var pane = el("div", "evidence-pane");
    var head = el("div", "evidence-head");
    head.appendChild(el("span", "", "原文证据"));
    head.appendChild(el("span", "", dimension.evidence.length + " 条 · 全部命中"));
    pane.appendChild(head);

    var list = el("ul", "evidence-list");
    dimension.evidence.forEach(function (evidence, index) {
      var item = el("li", "evidence-item");
      var trigger = el("button", "evidence-trigger");
      trigger.type = "button";
      trigger.setAttribute("aria-expanded", "false");

      var top = el("span", "evidence-top");
      top.appendChild(el("span", "evidence-feature", evidence.feature));
      var toggle = el("span", "evidence-toggle", "展开上下文");
      top.appendChild(toggle);
      trigger.appendChild(top);
      trigger.appendChild(el("span", "evidence-quote", evidence.text));
      trigger.appendChild(el(
        "span",
        "evidence-meta",
        "《" + evidence.source_title + "》 · char_offset " + evidence.char_offset
      ));

      var context = el("div", "evidence-context");
      context.id = "ctx-" + dimension.key + "-" + index;
      context.hidden = true;
      trigger.setAttribute("aria-controls", context.id);

      if (evidence.context_truncated_before) {
        context.appendChild(el("span", "context-ellipsis", "…"));
      }
      context.appendChild(document.createTextNode(evidence.context_before));
      var mark = document.createElement("mark");
      mark.textContent = evidence.text;
      context.appendChild(mark);
      context.appendChild(document.createTextNode(evidence.context_after));
      if (evidence.context_truncated_after) {
        context.appendChild(el("span", "context-ellipsis", "…"));
      }

      trigger.addEventListener("click", function () {
        var willOpen = context.hidden;
        context.hidden = !willOpen;
        item.classList.toggle("is-open", willOpen);
        trigger.setAttribute("aria-expanded", String(willOpen));
        toggle.textContent = willOpen ? "收起上下文" : "展开上下文";
      });

      item.appendChild(trigger);
      item.appendChild(context);
      list.appendChild(item);
    });
    pane.appendChild(list);
    return pane;
  }

  function renderFoot(dimension) {
    var foot = el("footer", "card-foot");
    foot.appendChild(el("span", "verdict-label", "这条像你吗？"));

    var like = el("button", "verdict-btn", "像我");
    like.type = "button";
    like.dataset.verdict = "like";

    var unlike = el("button", "verdict-btn", "不像我");
    unlike.type = "button";
    unlike.dataset.verdict = "unlike";

    var status = el("span", "verdict-status", "未确认");
    foot.appendChild(like);
    foot.appendChild(unlike);
    foot.appendChild(status);
    foot.appendChild(el(
      "span",
      "confidence-note",
      "置信 " + dimension.confidence + " · 证据 " + dimension.evidence.length + " 条"
    ));

    var noteWrap = el("div", "verdict-note-wrap");
    noteWrap.hidden = true;
    var noteInput = el("input", "verdict-note");
    noteInput.type = "text";
    noteInput.maxLength = 120;
    noteInput.placeholder = "补充说明（可选，会写入 confirm.json）";
    noteWrap.appendChild(noteInput);
    foot.appendChild(noteWrap);

    var profileVerdict = dimension.status === "confirmed"
      ? "like"
      : dimension.status === "rejected"
        ? "unlike"
        : null;
    var saved = effectiveVerdicts()[dimension.key];
    var currentVerdict = saved && (saved.value === "like" || saved.value === "unlike")
      ? saved.value
      : profileVerdict;
    var currentNote = saved && typeof saved.note === "string"
      ? saved.note
      : (dimension.user_note || "");

    function paint() {
      if (!currentVerdict) {
        like.classList.remove("is-active");
        unlike.classList.remove("is-active");
        status.textContent = "未确认";
        noteWrap.hidden = true;
        return;
      }
      var isLike = currentVerdict === "like";
      like.classList.toggle("is-active", isLike);
      unlike.classList.toggle("is-active", !isLike);
      noteWrap.hidden = false;
      if (noteInput.value !== currentNote) noteInput.value = currentNote;
      status.textContent = saved
        ? "待导出：" + (isLike ? "像我" : "不像我")
        : "档案状态：" + (isLike ? "已确认" : "已否决");
    }

    function saveDraft(value, note) {
      var verdicts = loadVerdicts();
      verdicts[dimension.key] = {
        value: value,
        at: new Date().toISOString(),
        note: note || "",
      };
      if (!saveVerdicts(verdicts)) {
        status.textContent = "本机存储不可用";
        return;
      }
      saved = isApplied(dimension, verdicts[dimension.key]) ? null : verdicts[dimension.key];
      refreshExportCount();
    }

    like.addEventListener("click", function () {
      currentVerdict = "like";
      currentNote = noteInput.value;
      saveDraft("like", currentNote);
      paint();
    });

    unlike.addEventListener("click", function () {
      currentVerdict = "unlike";
      currentNote = noteInput.value;
      saveDraft("unlike", currentNote);
      paint();
    });

    noteInput.addEventListener("input", function () {
      if (!currentVerdict) return;
      currentNote = noteInput.value;
      saveDraft(currentVerdict, currentNote);
      paint();
    });

    paint();
    return foot;
  }

  function renderCard(dimension) {
    var card = el("article", "feature-card");
    card.dataset.dim = dimension.key;

    var head = el("header", "card-head");
    head.appendChild(el("span", "card-index", String(dimension.slot).padStart(2, "0")));

    var title = el("div", "card-title");
    title.appendChild(el("h3", "", dimension.name));
    title.appendChild(el("p", "card-sub", SUBTITLES[dimension.key] || dimension.primary.label));
    head.appendChild(title);

    var chips = el("div", "card-chips");
    var stability = levelChip(dimension.primary.level, "稳定度");
    stability.title = "主指标 CV " + (
      dimension.primary.cv === null || dimension.primary.cv === undefined
        ? "—"
        : Number(dimension.primary.cv).toFixed(3)
    );
    chips.appendChild(stability);
    var confidence = el("span", "chip confidence", "置信 " + dimension.confidence);
    confidence.title = dimension.confidence_rationale || "";
    chips.appendChild(confidence);
    if (dimension.status === "confirmed" || dimension.status === "rejected") {
      chips.appendChild(el(
        "span",
        "chip status-chip status-" + dimension.status,
        dimension.status === "confirmed" ? "已确认" : "已否决"
      ));
    }
    head.appendChild(chips);
    card.appendChild(head);

    var body = el("div", "card-body");
    body.appendChild(renderMetric(dimension));
    body.appendChild(renderEvidence(dimension));
    card.appendChild(body);
    card.appendChild(renderFoot(dimension));
    return card;
  }

  function setupExplainPanel() {
    var fab = $("#explain-fab");
    var panel = $("#explain-panel");
    if (!fab || !panel) return;

    function setOpen(open) {
      panel.hidden = !open;
      fab.setAttribute("aria-expanded", String(open));
    }

    fab.addEventListener("click", function () {
      setOpen(panel.hidden);
    });

    $("#explain-close").addEventListener("click", function () {
      setOpen(false);
    });

    document.addEventListener("click", function (event) {
      if (panel.hidden) return;
      if (panel.contains(event.target) || fab.contains(event.target)) return;
      setOpen(false);
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") setOpen(false);
    });
  }

  function refreshModeUI() {
    var mode = (DATA && DATA.meta && DATA.meta.mode) || window.YUCANG_MODE || "personal";
    document.querySelectorAll(".mode-option").forEach(function (link) {
      var active = link.dataset.mode === mode;
      link.classList.toggle("is-active", active);
      link.setAttribute("aria-selected", String(active));
    });
    setText("mode-tag", mode === "demo" ? "示例档案 · 虚构样例" : "训练记录 · 示例数据");
    setText(
      "path-note",
      mode === "demo"
        ? "想快速验一遍就按这四步点；每一步的数字就是当前示例档案的真实数量。"
        : "语料数字来自你的真实档案；训练记录、同题对照与过程卡为示例，用于演示闭环。"
    );
    setText(
      "compare-title",
      mode === "demo" ? "同一道题，两种写法" : "同一道题，两种写法（示例）"
    );
    setText(
      "drafts-note",
      mode === "demo"
        ? "过程卡生成在 exports/ 后自动出现在这里，点击在新标签打开。每份卡逐段标来源；改写与 AI 起稿的差异不足 25% 时自动降级为 AI 起稿。"
        : "以下为示例过程卡，用于展示逐段来源标注；真实成稿生成后会出现在这里。"
    );
    if ((window.YUCANG_VIEW || "archive") === "archive") {
      document.title = (mode === "demo" ? "示例档案" : "真实档案") + " · 文风档案";
    }
    refreshGuide();
  }

  function setupModeSwitch() {
    document.querySelectorAll(".mode-option").forEach(function (link) {
      link.addEventListener("click", function (event) {
        var current = (DATA && DATA.meta && DATA.meta.mode) || window.YUCANG_MODE || "personal";
        if (link.dataset.mode === current) {
          event.preventDefault();
        }
      });
    });
    refreshModeUI();
  }

  function setupExportButton() {
    var button = $("#export-confirm");
    if (!button) return;
    button.addEventListener("click", exportConfirmJson);
    refreshExportCount();
  }

  function diagnosisRecords() {
    var raw = window.YUCANG_DIAGNOSES;
    var records = Array.isArray(raw)
      ? raw
      : (raw && Array.isArray(raw.records) ? raw.records : []);
    return records.slice().sort(function (left, right) {
      var a = (left.date || "") + "-" + (left.slug || "");
      var b = (right.date || "") + "-" + (right.slug || "");
      if (a < b) return 1;
      if (a > b) return -1;
      return 0;
    });
  }

  function statusClass(status) {
    if (status === "通过") return "pass";
    if (status === "有反例") return "counter";
    return "weak";
  }

  function statusChip(status) {
    return el("span", "diag-chip is-" + statusClass(status), status || "—");
  }

  function sixPassCount(record) {
    return (record.six_questions || []).filter(function (question) {
      return question.status === "通过";
    }).length;
  }

  function renderDiagnosisGrowth(records) {
    var section = $("#diag-growth");
    var bars = $("#diag-bars");
    var note = $("#diag-growth-note");
    if (!section || !bars) return;

    bars.textContent = "";
    if (!records.length) {
      section.hidden = true;
      return;
    }

    section.hidden = false;
    var recent = records.slice(0, 8).reverse();
    recent.forEach(function (record) {
      var total = (record.six_questions || []).length || 6;
      var pass = sixPassCount(record);
      var share = Math.round((pass / total) * 100);

      var bar = el("div", "diag-bar");
      bar.appendChild(el("span", "diag-bar-value", pass + "/" + total));
      var track = el("div", "diag-bar-track");
      var fill = el("span", "diag-bar-fill");
      fill.style.height = Math.max(share, 2) + "%";
      track.appendChild(fill);
      bar.appendChild(track);
      bar.appendChild(el("span", "diag-bar-date", formatDate(record.date).slice(5)));
      bar.title = (record.date || "") + " · " + (record.title || "") + " · 六问通过 " + pass + "/" + total;
      bars.appendChild(bar);
    });

    if (note) {
      note.textContent = "最近 " + recent.length +
        " 次 · 只统计六问中判为“通过”的项，不代表总分；不同文体（短评 / 演讲稿 / 课程论文）不宜直接比较。";
    }
  }

  function renderDiagnosisDetail(record) {
    var pane = $("#diag-detail");
    if (!pane) return;
    pane.textContent = "";

    var head = el("div", "diag-detail-head");
    head.appendChild(el("span", "diag-mode", record.mode || "—"));
    head.appendChild(el(
      "span",
      "diag-detail-date",
      formatDate(record.date) + " · " + (record.word_count || "—") + " 字"
    ));
    if (record.evidence_check) {
      head.appendChild(el(
        "span",
        "diag-hit",
        "证据 " + record.evidence_check.hit + "/" + record.evidence_check.total
      ));
    }
    pane.appendChild(head);

    pane.appendChild(el("h2", "diag-detail-title", record.title || record.slug || "训练记录"));
    if (record.question_id || record.question_title) {
      pane.appendChild(el(
        "p",
        "diag-detail-meta",
        (record.question_id ? record.question_id + " · " : "") + (record.question_title || "")
      ));
    }

    var sourceFile = record.source_name || record.source;
    if (sourceFile) {
      var sourceName = String(sourceFile).split(/[\/\\]/).pop().replace(/\.md$/i, "");
      pane.appendChild(el(
        "p",
        "diag-source",
        "原文出处：《" + sourceName + "》 · " + sourceFile
      ));
    }

    pane.appendChild(el("h3", "diag-block-title", "五项诊断"));
    (record.dimensions || []).forEach(function (dimension) {
      var row = el("div", "diag-row");
      var top = el("div", "diag-row-top");
      top.appendChild(el("span", "diag-row-name", dimension.name || dimension.key || "—"));
      top.appendChild(statusChip(dimension.verdict));
      row.appendChild(top);
      if (dimension.location) row.appendChild(el("p", "diag-location", dimension.location));
      if (dimension.evidence) row.appendChild(el("blockquote", "diag-quote", dimension.evidence));
      if (dimension.comment) row.appendChild(el("p", "diag-row-note", dimension.comment));
      pane.appendChild(row);
    });

    pane.appendChild(el("h3", "diag-block-title", "辩证六问"));
    (record.six_questions || []).forEach(function (question) {
      var row = el("div", "diag-row");
      var top = el("div", "diag-row-top");
      top.appendChild(el("span", "diag-row-name", question.question || question.key || "—"));
      top.appendChild(statusChip(question.status));
      row.appendChild(top);
      if (question.evidence) row.appendChild(el("blockquote", "diag-quote", question.evidence));
      if (question.note) row.appendChild(el("p", "diag-row-note", question.note));
      pane.appendChild(row);
    });

    if (record.notes) {
      var notes = el("div", "diag-notes");
      notes.appendChild(el("h3", "diag-block-title", "记录"));
      notes.appendChild(el("p", "", record.notes));
      pane.appendChild(notes);
    }

    var linkedCard = processCards().filter(function (card) {
      return card.diagnosis_slug && card.diagnosis_slug === record.slug;
    })[0];
    if (linkedCard) {
      var cardLink = el("a", "diag-card-link", "看这道题的过程卡 · " + (linkedCard.title || linkedCard.file) + " ↗");
      cardLink.href = linkedCard.href || ("../exports/" + (linkedCard.file || ""));
      cardLink.target = "_blank";
      cardLink.rel = "noopener";
      pane.appendChild(cardLink);
    }

    pane.appendChild(el("p", "diag-disclaimer", "不设总分，不排名。"));
  }

  function renderDiagnosis() {
    var records = diagnosisRecords();
    var layout = $("#diag-layout");
    var empty = $("#diag-empty");
    var list = $("#diag-list");
    if (!list) return;

    renderDiagnosisGrowth(records);

    if (!records.length) {
      if (layout) layout.hidden = true;
      if (empty) empty.hidden = false;
      if (!window.YUCANG_DIAGNOSES) {
        setText("diag-empty-title", "诊断数据未加载");
        setText("diag-empty-text", "找不到 diagnosis-demo.js；请把它与本页放在同一目录，或重新打包 dist。");
      } else {
        setText("diag-empty-title", "还没有训练记录");
        setText("diag-empty-text", "完成第一次训练后出现在这里。");
      }
      return;
    }

    if (empty) empty.hidden = true;
    if (layout) layout.hidden = false;
    list.textContent = "";

    records.forEach(function (record, index) {
      var item = el("li", "diag-list-item");
      var button = el("button", "diag-item" + (index === 0 ? " is-active" : ""));
      button.type = "button";
      button.appendChild(el("span", "diag-item-date", formatDate(record.date).slice(5)));

      var main = el("span", "diag-item-main");
      main.appendChild(el("span", "diag-item-title", record.title || record.slug || "训练记录"));
      main.appendChild(el("span", "diag-item-sub",
        (record.mode || "—") + " · " + (record.word_count || "—") + " 字 · 六问 " +
          sixPassCount(record) + "/" + ((record.six_questions || []).length || 6)
      ));
      button.appendChild(main);

      button.addEventListener("click", function () {
        list.querySelectorAll(".diag-item").forEach(function (node) {
          node.classList.remove("is-active");
        });
        button.classList.add("is-active");
        renderDiagnosisDetail(record);
      });

      item.appendChild(button);
      list.appendChild(item);
    });

    renderDiagnosisDetail(records[0]);
  }

  function processCards() {
    var raw = window.YUCANG_PROCESS_CARDS;
    var cards = Array.isArray(raw)
      ? raw
      : (raw && Array.isArray(raw.cards) ? raw.cards : []);
    return cards.slice().sort(function (left, right) {
      var a = (left.date || "") + "-" + (left.file || "");
      var b = (right.date || "") + "-" + (right.file || "");
      if (a < b) return 1;
      if (a > b) return -1;
      return 0;
    });
  }

  function renderRecentDrafts() {
    var list = $("#draft-list");
    var empty = $("#draft-empty");
    if (!list) return;

    var cards = processCards();
    list.textContent = "";
    if (!cards.length) {
      if (empty) {
        empty.hidden = false;
        empty.textContent = window.YUCANG_PROCESS_CARDS
          ? "还没有过程卡。生成后会出现在这里。"
          : "过程卡数据未加载：找不到 process-cards-demo.js，请把它与本页放在同一目录。";
      }
      return;
    }

    if (empty) empty.hidden = true;
    cards.forEach(function (card) {
      var link = el("a", "draft-card");
      link.href = card.href || ("../exports/" + (card.file || ""));
      link.target = "_blank";
      link.rel = "noopener";

      var main = el("span", "draft-card-main");
      main.appendChild(el("span", "draft-card-date", formatDate(card.date)));
      main.appendChild(el("span", "draft-card-title", card.title || card.file || "过程卡"));
      main.appendChild(el(
        "span",
        "draft-card-sub",
        "漂移 " + (card.drift_count || 0) + " 项 · 明显 " + (card.major_count || 0) +
          " · " + (card.cjk || "—") + " 字"
      ));
      link.appendChild(main);
      link.appendChild(el("span", "draft-card-arrow", "打开 ↗"));
      list.appendChild(link);
    });
  }

  function setupViewTabs() {
    var view = window.YUCANG_VIEW || "archive";
    var mode = window.YUCANG_MODE || "personal";
    var archiveTab = $("#tab-archive");
    var diagnosisTab = $("#tab-diagnosis");
    var questionsTab = $("#tab-questions");
    var archiveView = $("#archive-view");
    var diagnosisView = $("#diagnosis-view");
    var questionsView = $("#questions-view");

    if (archiveTab) {
      archiveTab.href = mode === "personal" ? "#personal" : "#demo";
      archiveTab.classList.toggle("is-active", view === "archive");
      archiveTab.setAttribute("aria-selected", String(view === "archive"));
    }
    if (diagnosisTab) {
      diagnosisTab.href = mode === "personal" ? "#personal-diagnosis" : "#diagnosis";
      diagnosisTab.classList.toggle("is-active", view === "diagnosis");
      diagnosisTab.setAttribute("aria-selected", String(view === "diagnosis"));
    }
    if (questionsTab) {
      questionsTab.href = mode === "personal" ? "#personal-questions" : "#questions";
      questionsTab.classList.toggle("is-active", view === "questions");
      questionsTab.setAttribute("aria-selected", String(view === "questions"));
    }
    if (archiveView) archiveView.hidden = view !== "archive";
    if (diagnosisView) diagnosisView.hidden = view !== "diagnosis";
    if (questionsView) questionsView.hidden = view !== "questions";
    document.body.classList.toggle("view-diagnosis", view === "diagnosis");

    document.querySelectorAll(".view-tab").forEach(function (tab) {
      tab.addEventListener("click", function (event) {
        if (tab.classList.contains("is-active")) event.preventDefault();
      });
    });

    if (view === "diagnosis") {
      document.title = "训练诊断 · 文风档案";
      renderDiagnosis();
    } else if (view === "questions") {
      document.title = "题库 · 文风档案";
      renderQuestions();
    }
  }

  function init() {
    DATA = window.YUCANG_DATA;
    refreshModeUI();
    setupViewTabs();
    renderRecentDrafts();
    renderQuestions();
    setupTry();
    renderCompare();
    setupBuilder();
    setupDashboardProcess();
    setupMastLinks();
    renderDemoPath();

    if (!DATA || !Array.isArray(DATA.dimensions)) {
      var banner = $("#data-error");
      var bannerText = $("#data-error-text");
      if (banner) banner.hidden = false;
      if (bannerText) bannerText.textContent = DATA_ERROR_HINT;
      var fallback = $("#feature-list");
      if (fallback) {
        fallback.appendChild(el(
          "p",
          "",
          "未找到档案数据。" + DATA_ERROR_HINT
        ));
      }
      return;
    }

    var totals = DATA.totals;
    var version = DATA.meta.profile_version_label || "v1";

    renderDashboard();
    renderUnlock(DATA.unlock);

    var featureList = $("#feature-list");
    DATA.dimensions.forEach(function (dimension) {
      featureList.appendChild(renderCard(dimension));
    });

    setupModeSwitch();
    setupExportButton();

    var check = DATA.evidence_check;
    setText(
      "footer-check",
      "证据命中 " + check.in_hit + " / " + check.total +
        " · offset " + check.offset_hit + " / " + check.total
    );
    setText(
      "explain-meta",
      "生成于 " + DATA.meta.generated_at + " · " + version + " · " +
        totals.documents + " 篇 / " + numberFormat.format(totals.cjk_chars) +
        " 字 · 无网络请求"
    );

    setupExplainPanel();
  }

  window.YUCANG_START = init;
})();
