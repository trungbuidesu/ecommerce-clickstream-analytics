# Commit Rules (Quy ước commit)

Nguồn chuẩn cho developer và AI agent. Mirror Cursor: [`.cursor/rules/commit.mdc`](../.cursor/rules/commit.mdc) (`alwaysApply: true`).

Khi sửa file này, **cập nhật đồng bộ** file `.mdc`.

---

## 1. Định dạng message

Dùng [Conventional Commits](https://www.conventionalcommits.org/):

```text
type(scope): short summary in English

Optional body explaining why (not only what).
```

- **Subject:** tiếng Anh, ~50–72 ký tự, tập trung **why**.
- **Body:** tùy chọn; có thể giải thích thêm (tiếng Anh ưu tiên cho git history thống nhất).

### Types thường dùng

| Type | Khi nào |
|---|---|
| `feat` | Tính năng mới |
| `fix` | Sửa lỗi |
| `docs` | Chỉ tài liệu |
| `chore` | Tooling, config, maintenance |
| `refactor` | Đổi cấu trúc, không đổi hành vi bên ngoài |
| `test` | Thêm/sửa test |
| `perf` | Tối ưu hiệu năng |

### Scope gợi ý (repo này)

`web`, `ingestion`, `sdk`, `loadgen`, `spark`, `infra`, `agent`, `schema`

---

## 2. Ví dụ

**Tốt**

```text
docs(agent): restructure layer specs for agent onboarding

feat(ingestion): accept batched clickstream events

fix(web): sample mouse moves to avoid request storms
```

**Xấu**

```text
update
fix stuff
WIP
asdf
```

---

## 3. An toàn git

- Chỉ commit khi người dùng **yêu cầu tường minh**.
- Không commit `.env` hoặc file chứa secrets.
- Không dùng `--no-verify`, `--no-gpg-sign` trừ khi được yêu cầu rõ.
- Không `push --force` lên `main`/`master`; cảnh báo nếu được yêu cầu.
- Không `git config` thay đổi giúp người dùng.
- Không amend commit đã push trừ khi được yêu cầu và đủ điều kiện an toàn.

---

## 4. Tài liệu vs code

- Đổi spec/rules trong `agent-documents/` hoặc `.cursor/rules/` → type `docs` (hoặc `chore` nếu chỉ mirror máy móc).
- Đổi đồng thời Markdown nguồn và `.mdc` mirror trong cùng commit khi có thể.
