export const buckets = {
  product: "Dùng để tổng hợp",
  service: "Nói về shop/giao hàng",
  flagged: "Cần thận trọng",
  uncertain: "Chưa rõ ràng",
  context_mismatch: "Có thể nói về sản phẩm khác",
};

export function parseReviewCsv(source) {
  const text = source.replace(/^\uFEFF/u, "");
  const rows = [];
  let row = [];
  let field = "";
  let quoted = false;
  let closed = false;
  for (let i = 0; i < text.length; i += 1) {
    const char = text[i];
    if (quoted) {
      if (char === '"' && text[i + 1] === '"') {
        field += '"';
        i += 1;
      } else if (char === '"') {
        quoted = false;
        closed = true;
      } else {
        field += char;
      }
    } else if (char === "," || char === "\r" || char === "\n") {
      row.push(field);
      field = "";
      closed = false;
      if (char !== ",") {
        rows.push(row);
        row = [];
        if (char === "\r" && text[i + 1] === "\n") i += 1;
      }
    } else if (char === '"' && field === "" && !closed) {
      quoted = true;
    } else if (closed || char === '"') {
      throw new Error("Dấu ngoặc kép trong CSV không hợp lệ.");
    } else {
      field += char;
    }
  }
  if (quoted) throw new Error("CSV còn trường chưa đóng dấu ngoặc kép.");
  if (field || row.length || closed) rows.push([...row, field]);
  const header = rows.shift() ?? [];
  const column = header.indexOf("review_text");
  const id = header.indexOf("review_id");
  if (column < 0 || new Set(header).size !== header.length) {
    throw new Error("CSV cần có cột review_text và các tên cột duy nhất.");
  }
  return rows.map((cells) => {
    if (cells.length !== header.length) throw new Error("Số trường trong một dòng CSV không khớp.");
    return id < 0 ? { text: cells[column] } : { text: cells[column], review_id: cells[id] };
  });
}
