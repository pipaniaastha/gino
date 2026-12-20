// The only file that talks to the backend. Same routes locally and on AWS.
import { API_BASE } from "./config.js";

const base = API_BASE.replace(/\/+$/, "");
const TIMEOUT_MS = 15000;

export class ApiError extends Error {
  /** text: [hi, en] from the server, when it sent one. */
  constructor(status, text) {
    super(`API error ${status}`);
    this.status = status;
    this.text = text;
  }
}

async function call(path, body) {
  const stop = new AbortController();
  const timer = setTimeout(() => stop.abort(), TIMEOUT_MS);
  try {
    const response = await fetch(base + path, body === undefined ? { signal: stop.signal } : {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify(body), signal: stop.signal,
    });
    const data = await response.json().catch(() => null);
    if (!response.ok || !data) {
      throw new ApiError(response.status, data?.error?.hi ? [data.error.hi, data.error.en] : null);
    }
    return data;
  } finally {
    clearTimeout(timer);
  }
}

/** owner: { village } for an ASHA check, { family } for a check at home. */
export const createUpload = (age_months, mode, owner) => call("/upload-url", { age_months, mode, ...owner });
export const getResult = (id) => call(`/result?id=${encodeURIComponent(id)}`);
export const getFamilyCases = (family) => call(`/cases?family=${encodeURIComponent(family)}`);
export const getVillageCases = (village) => call(`/cases?village=${encodeURIComponent(village)}`);
export const subscribe = (email, family) => call("/subscribe", { email, family });
export const getPushKey = () => call("/push-key");
export const savePush = (subscription, family) => call("/push-subscribe", { subscription, family });
export const saveCorrection = (checkId, breath_times) => call("/correction", { checkId, breath_times });

/** PUT the clip with XMLHttpRequest, because fetch cannot report upload progress. */
export function putClip(upload, blob, onProgress) {
  const request = new XMLHttpRequest();
  const done = new Promise((resolve, reject) => {
    request.open("PUT", upload.uploadUrl);
    for (const [name, value] of Object.entries(upload.headers)) request.setRequestHeader(name, value);
    request.upload.onprogress = (e) => e.lengthComputable && onProgress(e.loaded / e.total);
    request.onload = () => (request.status < 300 ? resolve() : reject(new ApiError(request.status)));
    request.onerror = request.onabort = () => reject(new ApiError(0));
    request.send(blob);
  });
  return { done, abort: () => request.abort() };
}
