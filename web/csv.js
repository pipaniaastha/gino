// Checks of one or more villages as a file for Excel. The names come from this phone; there are never family codes.
import { kindOf, plain } from "./ui.js";

export const RESULT_TEXT = {
  FAST: "fast", NOT_FAST: "not_fast", BORDERLINE: "borderline_short", INCONCLUSIVE: "inconclusive_short",
};

export const two = (number) => String(number).padStart(2, "0");
const dateText = (date) => `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;

/** Quoted, and never read by Excel as a formula, whatever the name of a child or village. */
function cell(value) {
  const text = String(value ?? "");
  return `"${(/^[\s]*[=+\-@]/.test(text) ? `'${text}` : text).replaceAll('"', '""')}"`;
}

/** name of a check: "" when it was made on another phone. corrected: true, false, or null when it could not be looked up. */
export function checksCsv(checks) {
  const rows = checks.map((check) => {
    const kind = kindOf(check);
    const time = new Date(check.createdAt);
    return [`${dateText(time)} ${two(time.getHours())}:${two(time.getMinutes())}`, check.village, check.name, check.age_months,
      plain(RESULT_TEXT[kind]), kind === "INCONCLUSIVE" ? "" : check.bpm,
      plain(check.corrected === null ? "unknown" : check.corrected ? "yes" : "no")];
  });
  const titles = ["csv_time", "village", "child_name", "age_label", "step_result", "bpm", "corrected_by_asha"].map((key) => plain(key));
  // The byte order mark tells Excel that this is UTF-8; without it Hindi is unreadable.
  return "\uFEFF" + [titles, ...rows].map((row) => row.map(cell).join(",") + "\r\n").join("");
}

/** subject: a village, or "all-villages". */
export function csvName(subject) {
  const safe = subject.replace(/[\\/:*?"<>|\s\u0000-\u001f]+/g, "-");
  return `gino-checks-${safe}-${dateText(new Date())}.csv`;
}

export function download(name, text) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
  const link = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000); // some phones read the file late
}
