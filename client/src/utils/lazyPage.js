import { lazy } from "react";

const KEY = "geoknow_page_reload";

function reloadedBefore() {
  try {
    return !!sessionStorage.getItem(KEY);
  } catch {
    return true; // no place for a note: better not to reload at all
  }
}

function noteReload(on) {
  try {
    if (on) sessionStorage.setItem(KEY, "1");
    else sessionStorage.removeItem(KEY);
  } catch {
    // reloadedBefore() answers for this case
  }
}

/** Load the site once more. The browser may have kept a wrong answer for the missing file: ask for it anew first. */
export async function loadAgain(error) {
  if (error?.request) await fetch(error.request, { cache: "reload" }).catch(() => {});
  window.location.reload();
}

// -jr The build gives every file a name that changes with its content. A tab that
// was opened before a new version went online asks for a page file that is gone.
// Loading the site once more fetches the new names. The note in sessionStorage
// keeps a file that is really missing from causing an endless loop.
export default function lazyPage(load) {
  return lazy(async () => {
    try {
      const page = await load();
      noteReload(false);
      return page;
    } catch (error) {
      if (reloadedBefore() || !navigator.onLine) throw error; // PageError.js shows a message
      noteReload(true);
      loadAgain(error);
      return new Promise(() => {}); // nothing to show until the reload
    }
  });
}
