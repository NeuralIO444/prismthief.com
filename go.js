// Show short-links (SPEC SS9): pages under /go/<show>/ carry a
// go-target meta naming the page they were minted for. The target is
// frozen at minting — repair to the nearest living page only if the
// target truly disappears. The redirect waits a beat so the
// GoatCounter beacon on the stub page lands first; the meta refresh
// on the stub is the no-JavaScript backstop.
(function () {
  var meta = document.querySelector('meta[name="go-target"]');
  if (!meta) return;
  var target = meta.getAttribute('content');
  setTimeout(function () { window.location.replace(target); }, 650);
})();
