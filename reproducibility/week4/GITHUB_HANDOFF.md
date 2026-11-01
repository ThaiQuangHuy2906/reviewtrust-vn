# Phần GitHub còn cần xác minh — T02

Cập nhật 30/10/2026. Phân công ROADMAP giữ nguyên. Đây là hướng dẫn cho người có quyền phù hợp, không phải bằng chứng rằng các thiết lập đã được bật.

**Phạm vi khi đọc lại ngày 01/11/2026:** các kết quả bên dưới là ghi nhận ngày 30/10, chưa phải lần kiểm GitHub mới. T02 vẫn thuộc Minh. D-57 đã bỏ đề xuất Huy hỗ trợ T02; không đưa hướng dẫn này vào việc còn thiếu của Huy. Trạng thái hiện hành được tổng hợp ở [PROJECT_STATUS](../../docs/PROJECT_STATUS.md).

Theo D-54, T02 không còn bắt buộc issue, nhãn issue hoặc assignee; GitHub Project là tùy chọn. Theo dõi tiến độ và bằng chứng trực tiếp trong ROADMAP. Tệp `github_issues.json` chỉ giữ lịch sử, không phải danh sách phải tiếp tục xử lý.

## Đã kiểm tra bằng kết nối GitHub

- Repository `ThaiQuangHuy2906/reviewtrust-vn` là private.
- Tài khoản kết nối của Minh là `AIVIETNAM-AIO-Heart208`, có quyền write, không có quyền administration.
- Endpoint nhánh báo `main` được bảo vệ, chưa có required status contexts khi kiểm đầu tác vụ.
- Đọc toàn bộ branch protection trả HTTP 403 do giới hạn quyền integration. Không suy ra số lượt duyệt, áp dụng cho admin, force push hay xóa nhánh từ một cờ `protected`.
- Đã tạo issue cho 67 việc còn mở. Danh sách và người phụ trách nằm trong `github_issues.json`. Issue A01 #1 vẫn đóng; các việc đã xong không bị mở lại.

## Người có quyền admin kiểm tra trên GitHub

Vào Settings → Branches hoặc Rules → rule áp dụng cho `main`:

1. Giữ yêu cầu pull request; số lượt duyệt bắt buộc bằng **0** theo D-47.
2. Giữ áp dụng bảo vệ cho admin; không cho bypass không cần thiết.
3. Cấm force push và xóa `main`.
4. Chỉ sau khi workflow mới chạy thành công, thêm đúng check `test` và giữ check `validate` của workflow docs. Kiểm tên job thực tế ở PR trước khi lưu. Không đặt tên workflow `ci` làm required check thay tên job.
5. Ghi kết quả, ngày kiểm tra và liên kết run/PR vào dòng T02 trong ROADMAP. Không thử push thẳng lên `main`.

Integration hiện tại không có công cụ ghi branch protection; cấp write cho cộng tác viên không giải quyết giới hạn administration này.

## GitHub Project (tùy chọn)

Không cần tạo, nhập issue hoặc hoàn thiện Project để đóng T02. Nếu nhóm tự chọn dùng Project về sau, kiểm Project hiện có trước khi tạo mới; ROADMAP vẫn là nơi ghi phân công và bằng chứng. Hiện chưa xác minh trạng thái Project.

## Yêu cầu xóa issue ngày 30/10/2026

Minh đã yêu cầu xóa toàn bộ issue. Lần kiểm hiện tại có 68 issue (67 mở, 1 đóng), đã loại PR khỏi số đếm. Chưa xóa hoặc đóng thay thế issue nào.

Repo thuộc tài khoản cá nhân `ThaiQuangHuy2906`. Theo [GitHub Docs](https://docs.github.com/en/issues/tracking-your-work-with-issues/administering-issues/deleting-an-issue), chỉ tài khoản chủ repo cá nhân này có thể xóa issue. Tài khoản kết nối của Minh chỉ có quyền write; connector không có thao tác xóa và không có browser khả dụng. Huy cần thực hiện bằng tài khoản chủ repo.

Nếu dùng GitHub CLI, Huy đăng nhập đúng tài khoản chủ repo, rồi có thể thực hiện yêu cầu xóa mọi issue (cả mở lẫn đóng) bằng PowerShell:

```powershell
gh auth status
$taskIssueNumbers = gh issue list --repo ThaiQuangHuy2906/reviewtrust-vn --state all --limit 1000 --json number --jq '.[].number'
if ($LASTEXITCODE -ne 0) { throw 'Không lấy được danh sách issue.' }
foreach ($taskIssueNumber in $taskIssueNumbers) {
    gh issue delete $taskIssueNumber --repo ThaiQuangHuy2906/reviewtrust-vn --yes
    if ($LASTEXITCODE -ne 0) { throw 'Xóa thất bại; dừng để kiểm tra quyền.' }
}
```

Đây là hướng dẫn bàn giao, chưa được chạy trong phiên này. Cú pháp theo [gh issue list](https://cli.github.com/manual/gh_issue_list) và [gh issue delete](https://cli.github.com/manual/gh_issue_delete). PR không nằm trong danh sách `gh issue list`.
