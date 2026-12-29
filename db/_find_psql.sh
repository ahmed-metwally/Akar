# يُصدَر: يضع psql على PATH إن لم يكن عليه. لا يُنفَّذ وحدَه.
#
# **ولمَ موضعٌ واحدٌ لا ثلاثة.** مثبِّتُ PostgreSQL على وِندوز نادراً ما يضع
# `psql` على PATH، فكان كلُّ سكربتٍ يبحث عنه بنفسه: `dev.sh` يبحث، و`db/psql.sh`
# يبحث، **و`db/apply.sh` وحدَه لا يبحث** — وهو الوحيدُ الذي لا غنى عنه: بغيره
# لا هجرةَ تُطبَّق. فسقط على جهاز صاحب المستودع برسالةٍ تقول «القاعدة لم تستجب»
# **والقاعدةُ تعمل** (تذكرة #250).
#
# **ونسخةٌ ثالثةٌ من البحث كانت ستُصلح موضعاً وتترك الرابعَ** — فجُمع هنا.
find_psql() {
  command -v psql >/dev/null 2>&1 && return 0
  local bin
  for bin in "/c/Program Files/PostgreSQL"/*/bin \
             "/c/Program Files (x86)/PostgreSQL"/*/bin \
             /usr/lib/postgresql/*/bin \
             /usr/local/opt/libpq/bin \
             /opt/homebrew/opt/libpq/bin; do
    [ -x "$bin/psql" ] || [ -x "$bin/psql.exe" ] || continue
    PATH="$PATH:$bin"
  done
  export PATH
  command -v psql >/dev/null 2>&1
}
