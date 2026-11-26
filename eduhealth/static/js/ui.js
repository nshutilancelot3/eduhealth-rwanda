/* EduHealth — interface helpers that work with or without a connection.
 *
 * Narration, the text toggle, in-unit question marking and the storage check.
 * All of it is local: nothing here needs the network, because a CHW uses these
 * controls in exactly the situation where there is none.
 */
(function (global) {
  'use strict';

  /* ------------------------------------------------- password reveal */

  var EYE = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/></svg>';

  var EYE_OFF = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M2 12s3.6-7 10-7c2 0 3.8.7 5.3 1.6M22 12s-3.6 7-10 7c-2 0-3.8-.7-5.3-1.6"/>' +
    '<path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/><path d="m2 2 20 20"/></svg>';

  function attachReveal(input) {
    if (input.dataset.revealReady) return;
    input.dataset.revealReady = '1';

    var wrap = document.createElement('span');
    wrap.className = 'pw-wrap';
    input.parentNode.insertBefore(wrap, input);
    wrap.appendChild(input);

    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'pw-toggle';
    button.innerHTML = EYE;
    button.setAttribute('aria-label', 'Show');
    button.setAttribute('aria-pressed', 'false');

    button.addEventListener('click', function () {
      var shown = input.type === 'text';
      input.type = shown ? 'password' : 'text';
      button.innerHTML = shown ? EYE : EYE_OFF;
      button.setAttribute('aria-label', shown ? 'Show' : 'Hide');
      button.setAttribute('aria-pressed', shown ? 'false' : 'true');
      input.focus();
    });

    wrap.appendChild(button);
  }

  /* ------------------------------------------------------- narration */
  /* FR 3.3 — a CHW can replay the narration or switch on the text instead.
   *
   * This uses the phone's own speech synthesis so a unit is narrated with no
   * connection and with no audio file in the package. It is a stand-in: the
   * pilot deliverable is recorded Kinyarwanda narration by a native speaker,
   * because no low-end Android ships a Kinyarwanda voice. Where no usable voice
   * exists the control says so and shows the script instead of failing
   * silently — a CHW must never tap play and get nothing. */

  var speech = global.speechSynthesis || null;

  function voiceFor(lang) {
    if (!speech || !speech.getVoices) return null;
    var voices = speech.getVoices() || [];
    var wanted = lang === 'rw' ? ['rw', 'sw'] : ['en'];
    for (var i = 0; i < wanted.length; i++) {
      for (var j = 0; j < voices.length; j++) {
        if ((voices[j].lang || '').toLowerCase().indexOf(wanted[i]) === 0) return voices[j];
      }
    }
    return voices.length ? voices[0] : null;
  }

  function speak(text, lang, onEnd) {
    if (!speech || !text) { if (onEnd) onEnd(false); return false; }
    try {
      speech.cancel();
      var utterance = new SpeechSynthesisUtterance(text);
      var voice = voiceFor(lang);
      if (voice) { utterance.voice = voice; utterance.lang = voice.lang; }
      utterance.rate = 0.92;          // slower: this is new vocabulary
      utterance.onend = function () { if (onEnd) onEnd(true); };
      utterance.onerror = function () { if (onEnd) onEnd(false); };
      speech.speak(utterance);
      return true;
    } catch (e) {
      if (onEnd) onEnd(false);
      return false;
    }
  }

  var ICON_PLAY = '<svg class="icon" width="24" height="24" viewBox="0 0 24 24" fill="none" ' +
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M7 4.5v15l13-7.5z"/></svg>';
  var ICON_PAUSE = '<svg class="icon" width="24" height="24" viewBox="0 0 24 24" fill="none" ' +
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M8 4.5h3.5v15H8z"/><path d="M14.5 4.5H18v15h-3.5z"/></svg>';

  function initNarration() {
    var button = document.querySelector('[data-narrate]');
    if (!button) return;
    var script = document.querySelector('[data-narration-script]');
    var playing = false;

    function stop() {
      playing = false;
      button.innerHTML = ICON_PLAY;
      if (speech) { try { speech.cancel(); } catch (e) { /* nothing playing */ } }
    }

    function start() {
      var ok = speak(button.dataset.text, button.dataset.lang, function () { stop(); });
      if (!ok) {
        // No voice on this phone. Show the script rather than do nothing.
        if (script) script.hidden = false;
        showText(true);
        return;
      }
      playing = true;
      button.innerHTML = ICON_PAUSE;
    }

    button.addEventListener('click', function () {
      if (playing) stop(); else start();
    });

    var replay = document.querySelector('[data-replay]');
    if (replay) {
      replay.addEventListener('click', function () { stop(); start(); });
    }

    // Leaving the screen must not leave a voice talking in someone's pocket.
    global.addEventListener('pagehide', stop);
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) stop();
    });
  }

  /* ------------------------------------------------------ text toggle */

  function showText(on) {
    var body = document.querySelector('[data-unit-text]');
    var toggle = document.querySelector('[data-toggle-text]');
    if (!body) return;
    body.hidden = !on;
    if (toggle) {
      toggle.setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    try { localStorage.setItem('eduhealth:text', on ? '1' : '0'); } catch (e) { /* private mode */ }
  }

  function initTextToggle() {
    var toggle = document.querySelector('[data-toggle-text]');
    var body = document.querySelector('[data-unit-text]');
    if (!toggle || !body) return;

    var saved = null;
    try { saved = localStorage.getItem('eduhealth:text'); } catch (e) { /* private mode */ }
    if (saved === '1') showText(true);

    toggle.addEventListener('click', function () { showText(body.hidden); });
  }

  /* -------------------------------------------- in-unit question (FR 3.4) */
  /* Marked on the phone, with the feedback spoken as well as shown. It is
   * practice inside the lesson, so it is not scored and not synced. */

  function initInUnit() {
    var button = document.querySelector('[data-check]');
    if (!button) return;
    var form = button.closest('[data-inunit]');
    var target = form && form.querySelector('[data-inunit-result]');
    if (!form || !target) return;

    button.addEventListener('click', function () {
      var picked = form.querySelector('input[name="answer"]:checked');
      if (!picked) {
        target.innerHTML = '<div class="flash error">Choose an answer.</div>';
        return;
      }
      var right = picked.value === button.dataset.correct;
      var heading = right ? button.dataset.right : button.dataset.wrong;
      var feedback = button.dataset.feedback || '';

      target.innerHTML =
        '<div class="card review ' + (right ? 'ok' : 'bad') + '">' +
        '<strong>' + escapeHtml(heading) + '</strong>' +
        '<p class="muted">' + escapeHtml(feedback) + '</p></div>';

      speak(heading + '. ' + feedback, button.dataset.lang);
    });
  }

  function escapeHtml(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  /* ------------------------------------------- storage check (FR 2.2) */
  /* Warn before a download if the phone is short of space, rather than letting
   * it fail half way through and leave a broken module behind. */

  function initStorageCheck() {
    var el = document.querySelector('[data-storage-check]');
    if (!el || !navigator.storage || !navigator.storage.estimate) return;

    navigator.storage.estimate().then(function (estimate) {
      var free = (estimate.quota || 0) - (estimate.usage || 0);
      var needKb = parseInt(el.dataset.needKb, 10) || 0;
      var freeMb = free / (1024 * 1024);
      var needMb = needKb / 1024;

      var note = document.createElement('span');
      note.textContent = ' · ' + freeMb.toFixed(0) + ' MB free';
      el.appendChild(note);

      // Ask for headroom, not just the exact size: a package that only just
      // fits leaves no room for the results the CHW is about to generate.
      if (freeMb < needMb * 2) {
        var warn = document.createElement('div');
        warn.className = 'flash error';
        warn.textContent = 'This phone is low on space. Free some space before downloading.';
        el.parentNode.appendChild(warn);
      }
    }).catch(function () { /* estimate unavailable; the download still works */ });
  }

  /* ------------------------------------------------------------- init */

  function init() {
    Array.prototype.forEach.call(
      document.querySelectorAll('input[type="password"]'), attachReveal
    );
    initNarration();
    initTextToggle();
    initInUnit();
    initStorageCheck();
  }

  global.EduUI = { speak: speak, escapeHtml: escapeHtml };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})(window);
