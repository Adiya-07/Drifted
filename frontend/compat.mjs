// Some mobile browsers support fetch but lack AbortSignal.timeout or storage access.
export function safeStore(name) {
  return {
    getItem(key) { try { return globalThis[name].getItem(key) } catch { return null } },
    setItem(key, value) { try { globalThis[name].setItem(key, value) } catch {} },
    removeItem(key) { try { globalThis[name].removeItem(key) } catch {} }
  };
}

export async function readJSON(url, options, timeout=12000) {
  const controller = typeof AbortController === "function" ? new AbortController() : null;
  let timer;
  const deadline = new Promise((_, reject) => {
    timer = setTimeout(() => {
      reject(new Error("Connection timed out. Try again."));
      controller?.abort();
    }, timeout);
  });
  async function load() {
    const res = await fetch(url, controller ? {...options, signal:controller.signal} : options);
    return {res, data:await res.json()};
  }
  try { return await Promise.race([load(), deadline]) }
  finally { clearTimeout(timer) }
}

// Safari before 14 does not provide Element.replaceChildren.
if (typeof Element !== "undefined" && !Element.prototype.replaceChildren) {
  Object.defineProperty(Element.prototype, "replaceChildren", {
    configurable:true, writable:true,
    value(...nodes) {
      while (this.firstChild) this.removeChild(this.firstChild);
      this.append(...nodes);
    }
  });
}
