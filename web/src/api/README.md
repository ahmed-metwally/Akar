# عميلُ البوابة

`schema.d.ts` **مولَّد**: `npm run generate:client`. لا يُحرَّر بيد — و`npm run
check:client` يفشل حين يفترق عن `contracts/openapi.yaml`، وهو في CI.

و`gateway.ts` هو الوحدةُ الوحيدة التي تفتح اتصالاً شبكياً في هذا التطبيق.
