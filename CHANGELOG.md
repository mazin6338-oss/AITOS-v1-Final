---
Architecture Version: 2.0
Release: Canonical v2
Status: Approved
Last Updated: 2026-07-25
---

# سجل التغييرات (CHANGELOG)

## [0.2.1] - 2026-12-13

### تغيير
- تصحيح حالات الوحدات في `PROJECT_STATUS.md` و `MODULE_INDEX.md` وفق مستويات الأدلة (E0–E7): MSTRUCT-11 هي الوحدة الوحيدة المنفذة (E3)، وأربع وحدات مواصفاتها مكتوبة (E1)، والبقية E0.
- تصحيح حالة Sprint 1 في `00_Architecture/ROADMAP.md` من "Implemented 100%" إلى "In Progress".
- اعتماد `00_Architecture/ROADMAP.md` خارطة طريق وحيدة، مع إضافة مراحل تسليم الوحدة (من `ROADMAP.md` السابق في الجذر).

### أزيل
- `ROADMAP.md` في الجذر و `00_Architecture/DEVELOPMENT_ROADMAP.md` (مكررة ومتعارضة).

## [0.2.0] - 2026-07-25

### أضيف
- المعمارية المعيارية AITOS v2.
- ملف `AITOS_Master_Architecture.md`.
- ملف `MODULE_INDEX.md`.
- ملف `DEVELOPMENT_ROADMAP.md`.
- ملف `ARCHITECTURE_VALIDATION.md`.
- ملف `INTERFACE_CONTRACTS.md`.
- ملف `ARCHITECTURE_RULES.md`.
- ملف `DEPENDENCY_MATRIX.md`.

### تغيير
- مزامنة وتوحيد معرفات الوحدات عبر المستودع بالكامل.
- تحديث هيكل المعمارية إلى الإصدار v2 الكنسي.
- توحيد ترويسات جميع وثائق المعمارية.

## [0.1.0] - 2026-07-25

### أضيف
- هيكل المستودع الأولي.
- مجلدات الوثائق: `docs/architecture/`، `docs/specifications/`، `docs/research/`، `docs/diagrams/`.
- نقل مواصفات الوحدات النمطية إلى `docs/specifications/`.
