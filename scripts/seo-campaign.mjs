import fs from "node:fs";
import path from "node:path";

// Router IDs stay stable so existing model assignments and failover still work.
export const stations = [
  ["architect-researcher", "Intake và đo lường", "Ghi tài sản, thị trường, người dùng, mục tiêu kinh doanh, KPI và dữ liệu nền. Ghi giới hạn truy cập."],
  ["design-director", "Nghiên cứu nhu cầu", "Đối chiếu nguồn, phân loại intent và bề mặt tìm kiếm, kiểm tra kết quả cạnh tranh thực tế. Ghi cơ hội và giả thuyết."],
  ["backend-cms-devops", "Kiểm toán tài sản", "Kiểm tra mẫu URL, listing hoặc video thực tế theo nền tảng. Ghi cách tái kiểm, mức ảnh hưởng và thứ tự sửa."],
  ["frontend-mobile-game", "Triển khai SEO", "Tạo hoặc sửa tài sản theo brief. Lưu bản trước/sau, quyền xuất bản, biến thử nghiệm và cách hoàn tác."],
  ["qa-verifier-fixer", "QA và đo kết quả", "Tái kiểm trên mẫu, xác minh tracking, mẫu số và phân khúc. Tách kết quả đã đo khỏi hiệu quả còn chờ."],
  ["security-legal-auditor", "Phản biện độc lập", "Mở bằng chứng 5 trạm, rà chính sách và quyền sử dụng, ghi kết luận, việc tồn và ngày đo lại."],
];

export function seoPlan(projectId, brief) {
  return stations.map(([roleId, title, instruction], index) => {
    const station = index + 1;
    const reportFile = `AGENT-BAO-CAO/SEO-S${station}.json`;
    return {
      station, roleId, title, name: `${projectId}-seo-s${station}`, agent: title, reportFile,
      prompt: `Nhiệm vụ SEO: ${brief}. Trạm ${station}: ${instruction} Đọc AGENTS.md của chiến dịch, theo liên kết đến Docs/rules.md và hai sổ SEO của công ty trước khi làm. Đọc bàn giao từ trạm trước nếu có. Trong thư mục chiến dịch ghi ${reportFile} theo hợp đồng Docs/rules.md. Dừng ở BLOCKED khi thiếu bằng chứng bắt buộc.`,
    };
  });
}

export function auditSeoReports(targetDir) {
  const root = fs.realpathSync(targetDir);
  const owners = new Set();
  let campaignId;
  const gates = stations.map(([, title], index) => {
    const station = index + 1;
    const errors = [];
    try {
      const report = JSON.parse(fs.readFileSync(path.join(root, "AGENT-BAO-CAO", `SEO-S${station}.json`), "utf8").replace(/^\uFEFF/, ""));
      for (const field of ["task_id", "agent", "finding", "next_step"]) {
        if (typeof report[field] !== "string" || !report[field].trim()) errors.push(`Thiếu ${field}`);
      }
      if (station === 1) campaignId = report.task_id;
      if (report.task_id !== campaignId) errors.push("Sai mã nhiệm vụ");
      if (report.station !== station || report.status !== "PASS") errors.push("Sai trạm hoặc chưa PASS");
      if (typeof report.agent === "string") {
        const owner = report.agent.trim().toLowerCase();
        if (owners.has(owner)) errors.push("Trùng người thực hiện giữa hai trạm");
        owners.add(owner);
      }
      if (!Array.isArray(report.evidence) || !report.evidence.length) errors.push("Thiếu danh sách bằng chứng");
      else for (const item of report.evidence) {
        if (typeof item !== "string" || !item.trim() || path.isAbsolute(item)) throw Error("Cần đường dẫn bằng chứng tương đối");
        const full = fs.realpathSync(path.resolve(root, item));
        const rel = path.relative(root, full);
        const info = fs.statSync(full);
        if (rel.split(path.sep)[0] === ".." || path.isAbsolute(rel) || /^AGENT-BAO-CAO[\\/]SEO-S[1-6]\.json$/i.test(rel) || !info.isFile() || !info.size) errors.push(`Bằng chứng không hợp lệ: ${item}`);
      }
    } catch (err) {
      errors.push(err.message);
    }
    return { station, title, errors };
  });
  return { profile: "SEO", verdict: gates.every(g => !g.errors.length) ? "REPORTS_VERIFIED" : "INCOMPLETE", gates };
}
