// Prism Thief — runtime-assembled contact links (issue #25).
// The email address is never present as a contiguous string in the served
// HTML, where harvester bots scrape it. Links carry the parts in data
// attributes; this script joins them into a mailto: href on load. Without
// JS the link still points at the page's contact section, where the
// Instagram DM route lives.
//
// Data flow (issue #33): the only values read from the DOM are this site's
// own data-email-* attributes, and they are never trusted blindly — the
// user and domain parts must pass strict anchored allowlists below before
// anything is assembled, the scheme is a hardcoded 'mailto:' literal, and
// the result is assigned through the href property while visible text goes
// through textContent. A part that fails validation leaves the link
// untouched, so a tampered attribute cannot smuggle quotes, spaces, or a
// foreign scheme into the href.
(function () {
  var USER_OK = /^[A-Za-z0-9._%+-]+$/;
  var DOMAIN_OK = /^[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$/;

  function assemble(el) {
    var user = el.getAttribute('data-email-user');
    var domain = el.getAttribute('data-email-domain');
    if (!user || !domain) return;
    if (!USER_OK.test(user) || !DOMAIN_OK.test(domain)) return;
    var href = 'mailto:' + user + '@' + domain;
    var params = [];
    var subject = el.getAttribute('data-email-subject');
    var body = el.getAttribute('data-email-body');
    if (subject) params.push('subject=' + encodeURIComponent(subject));
    if (body) params.push('body=' + encodeURIComponent(body));
    if (params.length) href += '?' + params.join('&');
    el.href = href;
    if (el.getAttribute('data-email-text') === 'address') {
      el.textContent = user + '@' + domain;
    }
  }

  function init() {
    var links = document.querySelectorAll('a.email-link');
    for (var i = 0; i < links.length; i++) assemble(links[i]);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
