#!/usr/bin/env bash
# يشغّل اختبارات الطبقة الوسيطة على القاعدة المحلية.
# يفترض أن db/apply.sh جرى بنجاح (أي أن RLS نافذ).
# **لا `-e`**: ملفٌّ أحمرُ في أوله كان يوقف الطقمَ فيُخفي حالَ الباقي — ووقع ذلك
# مرتين في ٢٦ ديسمبر، فلم تعمل ثمانيةُ ملفاتٍ منها فحصُ العقد. فيُجمَّع الفشلُ
# ويُعلَن في آخره، **ورمزُ الخروج يبقى غيرَ صفريٍّ إن فشل واحد**.
set -uo pipefail
failed=()
cd "$(dirname "$0")"
[ -f ../.env ] || { echo "لا يوجد .env في جذر المستودع"; exit 1; }
set -a; . ../.env; set +a
export PYTHONPATH="$PWD:$PWD/tests"
# **ترميزُ المخرَج مركزياً، لا في كل اختبارٍ على حدة.** على وِندوز تُشتقّ
# `stdout` من صفحة ترميز الكونسول (cp1252)، فأيُّ اختبارٍ أو أمرٍ فرعيٍّ يطبع
# عربيةً يسقط بـ`UnicodeEncodeError` **عند الطباعة لا عند العمل** — ويُقرأ فشلاً
# في المنطق. وقع ثلاث مرات: `apply.sh` (PGCLIENTENCODING) · الإدخالُ الإداري ·
# ومولِّدُ العقد. والسطرُ هنا يرثه كلُّ ابن.
export PYTHONIOENCODING="${PYTHONIOENCODING:-utf-8}"
python tests/test_db_identity.py || failed+=("test_db_identity")
python tests/test_document_retention.py || failed+=("test_document_retention")
python tests/test_service_schemas.py || failed+=("test_service_schemas")
python tests/test_identity_schema.py || failed+=("test_identity_schema")
python tests/test_verification_schema.py || failed+=("test_verification_schema")
python tests/test_markaz_lexicon.py || failed+=("test_markaz_lexicon")
python tests/test_tunable_values.py || failed+=("test_tunable_values")
python tests/test_village_lexicon.py || failed+=("test_village_lexicon")
python tests/test_tabi_normalization.py || failed+=("test_tabi_normalization")
# مسارُ قراءة الإعلانات: يحتاج القاعدةَ ومشروعَ الوحدة على المسار.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_listing_read.py || failed+=("test_listing_read")
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_listing_media.py || failed+=("test_listing_media")

# **ولا هجراتِ Django**: المخطَّطُ يملكه db/apply.sh وحدَه، ودورُ الخدمة بلا
# CREATE — فتحذيرُ «14 unapplied migration» كان يطلب ما يمنعه التصميم.
python tests/test_no_django_migrations.py || failed+=("test_no_django_migrations")

# **مسارُ العميلِ يطابق مسارَ الجارة**: ثلاثةُ أعطابٍ من هذا النوع كانت نافذةً معاً
# على `main` في ٢٩ ديسمبر — وسقطت بهوية Keycloak. **والحارسُ يمنع عودتَها**، ولا
# يمرُّ بالشبكة فلا بديلَ يُخفي عنه شيئاً.
python tests/test_client_paths.py || failed+=("test_client_paths")

# **عقودُ الأحداث وOutbox**: الناقلُ هو Postgres نفسُه (MELK-0048)، فما يُختبر
# أن الوصولَ لا يهمّ — نفسُ المعاملة، ومفتاحُ إبطالٍ من event_id، ولا تصريفَ
# قبل الأرشفة (#38).
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_outbox_and_contracts.py || failed+=("test_outbox_and_contracts")

# **السطحُ الإداريّ**: مهمةٌ ومستهلك، و**الفشلُ بصوتٍ لا النجاحُ الكاذب** —
# فمهمةٌ تجري بهوية الإدارة تصطدم بـRLS فترجع UPDATE 0 بلا خطأ (#74 · #92).
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_admin_surface.py || failed+=("test_admin_surface")

# **ولا تصنيفَ ثقةٍ يصل الباحث** (MELK-0019): مسحٌ على جسم الاستجابة، على
# العائلة لا على الصياغة — فالفكرةُ عادت ثلاثَ مرّاتٍ بثلاثِ صياغات.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_no_trust_tiers.py || failed+=("test_no_trust_tiers")

# **كيانُ المبنى**: بغيره لا توجد الشاشةُ التي يقع فيها فعلُ إزالة التكرار —
# وهو الأصلُ البيانيُّ الأول (#34 · MELK-0015 §2).
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_building_entity.py || failed+=("test_building_entity")

# **الاسمُ أربعةُ أعمدة**: المطابقةُ تعمل على الأجزاء بمُطابِقٍ حتميّ
# (MELK-0043 §3)، وتقطيعُ نصٍّ مخزَّنٍ لاحقاً خسارةٌ لا تُستعاد (#32).
PYTHONPATH="$PWD:$PWD/identity:$PWD/tests" python tests/test_identity_quad_name.py || failed+=("test_identity_quad_name")
# الإدخالُ الإداري: أثرٌ لا يُفلت، وبوّابةُ ملكيةٍ لا تُتجاوز.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_admin_entry.py || failed+=("test_admin_entry")
# بوّابةُ النشر: حدٌّ نافذٌ في القاعدة لا نيّةٌ في طبقة خدمة. ويحتاج
# `verification` على المسار للمطابقة الآلية.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/verification:$PWD/tests" \
  python tests/test_publish_path.py || failed+=("test_publish_path")
# دورةُ حياة الإعلان: الحالاتُ الثمانُ، والفترةُ السوقية سلسلةً، والنبضةُ بقفلةٍ
# في اتجاهٍ واحد. وأثرُ الردّ على الحالة في القاعدة لا في التطبيق.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" \
  python tests/test_listing_lifecycle.py || failed+=("test_listing_lifecycle")
# شجرةُ مصر الإدارية: كاملةٌ ومُتّسقةٌ، وعدُّها مُجمَّعٌ صعوداً.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_areas.py || failed+=("test_areas")
# حدودُ مصر: الاشتقاقُ من الدبوس، وGeoJSON للخريطة. **يعمل في وضعين ويقول
# أيَّهما**: بلا هندسةٍ يفحص البنيةَ وحدَها، فالمضلّعاتُ ليست في الهجرات
# (٧٫٢ مليون نقطة) بل يملؤها db/reference/load_boundaries.py.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_boundaries.py || failed+=("test_boundaries")
# الحسابُ عند أول دخولٍ بـKeycloak (MELK-0042 · تذكرة 04): يحتاج القاعدةَ ومشروعَ
# `identity`. **ومسارُ الرمز سقط معه `test_registration`**: القرارُ ألغى الـOTP.
SESSION_TOKEN_KEY="${SESSION_TOKEN_KEY:-test-signing-key}" \
  PYTHONPATH="$PWD:$PWD/identity" python tests/test_account_provisioning.py \
  || failed+=("test_account_provisioning")
# The inter-service client needs neither a database nor a service project.
python tests/test_service_client.py || failed+=("test_service_client")
# Runtime tests need the service project on the path and no database.
# ومفتاحُ التوقيع هنا كذلك: `identity` يمتنع عن الإقلاع بغيره منذ #65، وهذا
# الفحصُ يُقلعه ليقرأ إعداداته.
SESSION_TOKEN_KEY="${SESSION_TOKEN_KEY:-test-signing-key}" \
  PYTHONPATH="$PWD:$PWD/identity" python tests/test_service_runtime.py \
  || failed+=("test_service_runtime")
# The Gateway owns no schema, so its tests must never reach Postgres.
PYTHONPATH="$PWD:$PWD/analytics" python tests/test_visit_capture.py || failed+=("test_visit_capture")
PYTHONPATH="$PWD:$PWD/gateway" python tests/test_gateway.py || failed+=("test_gateway")
# The interface contract: fails on any difference that was not deposited.
PYTHONPATH="$PWD:$PWD/gateway" python tests/test_contract.py || failed+=("test_contract")

# ═══════════════════════════════════════════════════════════════════
echo
echo "═══════════════════════════════════════════════"
if [ ${#failed[@]} -eq 0 ]; then
  echo "الطقمُ كلُّه أخضر."
else
  echo "ملفاتٌ فشلت (${#failed[@]}):"
  for f in "${failed[@]}"; do echo "  ✗ $f"; done
  echo
  echo "وما بعدها عمل: الطقمُ لم يعد يقف عند أول حمرة."
  exit 1
fi
