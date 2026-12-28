# shellcheck shell=bash
# يُقرأ بـ`. db/load_env.sh <مسار .env>` من dev.sh وdb/apply.sh وservices/run-tests.sh.
#
# **ما يمرّره المستدعي يغلب .env** في DB_HOST وDB_PORT وDB_NAME. كان كلُّ سكربتٍ
# يقرأ .env بعد البيئة فيطغى عليها: `DB_NAME=akar_geo ./dev.sh` مسح قاعدةَ التطوير
# `akar` مرتين في ٢٨ ديسمبر ٢٠٢٦ والمستدعي يظنّه يصفّر قاعدةً مؤقتة. وإصلاحُ dev.sh
# وحده أسوأ: يصفّر akar_geo ثم يطبّق apply.sh الهجراتِ على akar — فالثلاثةُ هنا معاً.
load_env() {
  local file="$1" h="${DB_HOST-}" p="${DB_PORT-}" n="${DB_NAME-}"
  set -a; . "$file"; set +a
  [ -n "$h" ] && export DB_HOST="$h"
  [ -n "$p" ] && export DB_PORT="$p"
  [ -n "$n" ] && export DB_NAME="$n"
  return 0
}
