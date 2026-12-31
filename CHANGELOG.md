# Changelog

## [0.2.24](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.23...v0.2.24) (2026-12-31)


### Features

* **render:** add typed render_turntable tool with orbit manifest readback ([46dca59](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/46dca591a0ff4243d314b50076505f87f89a2245))
* **render:** add typed render_turntable tool with orbit manifest readback ([5aaae0c](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5aaae0c412ec5e9bd54f3faed281449f2c942a11))
* **scene:** add typed array_instances tool with postcondition readback ([de3094c](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/de3094c1e431ab98ff01390411642bf87af95187))
* **scene:** add typed array_instances tool with postcondition readback ([2dfe53b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2dfe53b312ca8517b97952509409510273f1319e))
* **scene:** add typed set_pivot tool with postcondition readback ([#275](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/275)) ([4e75cbd](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/4e75cbde7d00e96dc1c7d849200b85c87c153ed3))


### Bug Fixes

* **render:** address PR review findings for render_turntable ([e74e080](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e74e080e37ad05b68bd10f8935076ac4971abe6f))
* **scene:** address review findings in array_instances ([6dac1ce](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/6dac1ce67ecad111d74d59641d8b88550eebff7a))


### Code Refactoring

* **skills:** dedupe duplicate tool declarations across bundled skills ([915ed42](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/915ed42ea645dbe249c714babc5b0432209bf1d8))
* **skills:** dedupe duplicate tool declarations across bundled skills ([ecc2e08](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/ecc2e0850ec2670d4469ee4d8ae4f2534329f986)), closes [#156](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/156)


### Documentation

* **skills:** update llms tool lists and capture workflow for deduped exports ([32f4e9b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/32f4e9bb7881ec16c667a34a7a6c142e70c341c8))

## [0.2.23](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.22...v0.2.23) (2026-12-27)


### Features

* accept Alembic input through native geometry import ([#266](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/266)) ([9bf7db1](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/9bf7db11f2fde212aa3e8205bf4eafb315ba36bd))
* **skills:** add 3dsmax-mesh-ops recipe pack and contract tests ([#265](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/265)) ([927736f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/927736f18e7fff38e3b6ec3d0e6506a2bf36d7af))
* verify per-face material membership before assigning Multi/Sub slots ([#268](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/268)) ([d757cc2](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d757cc2cdaef962bcc28ac4f55d65e50480c1b51))


### Documentation

* **install:** adopt agent-first Install SOP v1 runbook contract ([f0eee7a](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/f0eee7a986a981db5b71418dcb1d71abc6461811))
* **install:** adopt agent-first Install SOP v1 runbook contract ([3080d41](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/3080d41bba581ea1bd0238546aec4fce4ae9a41c))
* **install:** align version ranges, exit codes, and catalog URL note ([7dc87b1](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/7dc87b1c2cd61ba80c4be4f274338a54085cad3f))
* **install:** clarify plan flags, exit 50 semantics, and MZP link ([9469530](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/946953074b60dd53db535bed2c7fae09116b0c31))
* **install:** scope uninstall exit 30 to hook ownership failures ([2c6484b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2c6484b006c753d1b4bc35e34d95cd2ee738889d))
* refresh the generated DCC Buddy host matrix pointer ([#264](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/264)) ([d37fa61](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d37fa610292ecd80fd6984b270c91ab336841f41))

## [0.2.22](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.21...v0.2.22) (2026-12-23)


### Features

* **modeling:** adopt shared model-state contract and fit verification ([#261](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/261)) ([6cff445](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/6cff445c38d93c9df79240e44789ccd39dd43fa6))


### Documentation

* **readme:** move Features ahead of Agent workflow and Installation ([#257](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/257)) ([d2752d6](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d2752d613900608f3c3685f2450654040a79875c))

## [0.2.21](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.20...v0.2.21) (2026-12-12)


### Features

* refresh DCC Buddy branding for 3ds Max ([48f593b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/48f593b5fefdeae83a3e8e1fba3dece52011e4dd))
* refresh DCC Buddy branding for 3ds Max ([02f9d65](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/02f9d65d6ffaeefc45bbc2b7f35487e813adec92))


### Bug Fixes

* clean up owned legacy and current 3ds Max menus ([e8f9c40](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e8f9c40b29d3dd1db139730710cb868d240df7ee))

## [0.2.20](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.19...v0.2.20) (2026-12-11)


### Bug Fixes

* forward the 3ds Max host version ([b514452](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/b51445295fe5740fca23ebd640430f677f0342a8))
* **install:** harden pip process-tree cleanup and ownership recovery ([c86dfd3](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/c86dfd3349d2a4e0dc365c8dc810131084f36338))
* **install:** reap full pip tree on every failure path before releasing package lock ([7693527](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/769352705fc187b2175bda5cb775400f88c19d6a))
* **install:** reap pip child before releasing package ownership on timeout ([a34062f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/a34062f8188e8e5ffe5049a0bb2201fdf55490d6))
* **install:** reap pip process tree on outer worker timeout and preserve timeout reason ([e09e037](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e09e0372b88c61a4c39ee952576341986269b8a3))
* **install:** replace private pip API with python -m pip worker boundary ([2621ca4](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2621ca42c7900d28772286b3e066f0a23a99e659))
* **install:** replace private pip API with python -m pip worker boundary ([fc621b6](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/fc621b6338ee6c18c808885e403c7425f020b482))
* **install:** verify process trees before releasing package ownership ([117147e](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/117147ef487a4841a74220dc9ceb467757058301))
* raise 3ds Max Core and Server baseline to 0.22.2 ([#247](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/247)) ([0aebd3c](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/0aebd3c86354ef8f79939f42d22c9f5e6804e3e6))
* require dcc-mcp-core 0.22.2 for the shared registry ([#250](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/250)) ([b32fdeb](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/b32fdeb2d01552ea83783bf2e62b1ab307818950))


### Documentation

* fail closed on stale Core pin and bind verify to intended host ([895b85b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/895b85bef74ff69fc53bc76bd98d1fb4b7de4c2d))
* make CLI the standard install path ([04d9b46](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/04d9b468ab2acbfe48a1219b9a4c5e9a2a0b2920))
* make CLI the standard install path ([3f557ff](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/3f557ff18ed6cf9b34de805db484163a2b735cbf))
* make dccmcp CLI the standard install and verify path ([a8e87e8](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/a8e87e807baf380b33ecc5bbb3bd20187b2dfb98))
* pass explicit host and interpreter to verify example ([cc89540](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/cc8954004989f340710924da428c24689f6a4e30))
* refresh the generated DCC-MCP host matrix pointer ([#244](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/244)) ([35ba1cc](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/35ba1cc4c96e3aa245a02037d0bb1a48e59d4ced))
* reject Core specifier bypasses and match the host process ([3d86e5d](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/3d86e5d2221783b34480749bf8a8f02a092f0349))
* validate Core constraints, pin the plan, and bind the host PID ([30752f4](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/30752f4d51a85aac6090cb9f260751c1d1582ef7))
* validate Core specifier and probe the intended live instance ([3079d09](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/3079d09b7d38e405757e431d7ddd7b3d3cc755a1))

## [0.2.19](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.18...v0.2.19) (2026-10-29)


### Features

* configure verified system units on empty scenes ([ed98109](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/ed98109432b03503bc743b9437e4003c0e0b7424))


### Bug Fixes

* accept callable native property values ([2457b87](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2457b870be43b1996eff7e33fd24edaad99d8dc3))
* apply frame rate before native timeline intervals ([c886720](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/c886720818073b4755e0445520fcb26b9f25dbbb))
* bind Arnold lights to native MAXtoA controls ([23a00af](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/23a00afb577f3cfe0c011eed459cddfc12beb316))
* commit complete lathe axis matrices atomically ([1cca0eb](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/1cca0eb5f2a4e85a911f1225a22e1842e146096c))
* harden native authoring rollback verification and input handling ([265a567](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/265a56754885d953338a7b5fa85e41af6676fe45))
* normalize native controller rotation conventions ([4838ec3](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/4838ec3f8349d543de1fa7feb1769507218f7a32))
* persist native Windows install file identities ([8e48786](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/8e48786ba5b5c9d004fe03f1c8e3daffa7aafbc6))
* preserve keyed pivots and read compound controller keys ([d0b78f7](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d0b78f7b9d2b6035b8fd2b03308769dcb6810646))
* preserve rotation units in native animation readback ([2cc3834](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2cc3834cc8393878398f581bd02a04b15e6a8adb))
* rebuild active CUI menus after callback registration ([77bb40a](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/77bb40a0996feed64aba6725eb52fac91089d7d9))
* rebuild saved menus while retaining shutdown cleanup ([e486715](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e486715d6625c1b3a50ba6130632e53aeba93f75))
* remove manual server lifecycle menu commands ([d01b560](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d01b5605ef9f03ef4b209600235ce9f3e7e25c9e))
* restore native spline state on failed edits and validate inputs early ([e0e7c0d](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e0e7c0d852c0581cb98ae454957d40e230b1f6ab))
* retain shutdown cleanup when menu rebuild fails ([6496d93](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/6496d93dfe94e92860503f1922904e8f40b01b87))
* revolve XZ lathe profiles around the verified Z axis ([c936d12](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/c936d12c5f53838d558ff75bf2ce4545cd345711))
* serialize native unit names without invoking wrappers ([0a0d182](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/0a0d18239f39d59c140764d732582f213eed2dca))
* unregister detached legacy menus before rebuilding ([968e587](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/968e5875dc98fc3974abdd55cf6945b62bece475))
* use a bundled read-only tool for install verification ([e9e7a02](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e9e7a026d1dad984deb92a4893f848bbc9ba3ee5))
* use native Physical camera constructor ([4a59a97](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/4a59a971fbb070d330a292d73844ff77d308563c))
* use native spline open and close operations ([33c6225](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/33c6225e08b242caea511fd5c75011454ad4dd4d))
* verify curve rollback commit and use live render aperture for camera FOV ([88e7265](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/88e72652bb9e0f41984fc25678983826db6a85b0))
* verify final object placement after rotation and scale ([5260746](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5260746e21ac3e8ec12fd64d2d13d2a873cd75d9))
* verify requested camera focal length natively ([e68b569](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e68b5693570dfcf50c92d6aed2fcb88a7fc8999c))
* write lathe axes through native nested property setters ([1d1c560](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/1d1c560f65ce152fd8e593bdea6953ffde0f3c4e))


### Documentation

* refresh the generated DCC-MCP host matrix pointer ([36b585a](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/36b585aead2f3ecbd1b4c56046e5e55a08cced4f))

## [0.2.18](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.17...v0.2.18) (2026-10-24)


### Bug Fixes

* restore mesh registration, box dimensions, and viewport capture ([#233](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/233)) ([5bf4bf8](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5bf4bf80863f8d77cc5ef1fa5d8b8760068701f9))

## [0.2.17](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.16...v0.2.17) (2026-10-17)


### Features

* **scene-query:** warn when a narrow-scope snapshot feeds a wide delta ([#228](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/228)) ([512c8e7](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/512c8e707ebd9d52c5fb2f69c1a139ee0b4dce28))


### Documentation

* refresh the generated DCC-MCP host matrix pointer ([ceefb8f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/ceefb8f5e93915bd4048b15f7f115a10fd0dd5c6))
* **scene-query:** clarify delta baseline payload ([#229](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/229)) ([b45b16d](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/b45b16d8035291ba8b1cd89656f6571d91b7557a))

## [0.2.16](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.15...v0.2.16) (2026-10-10)


### Bug Fixes

* **ci:** resolve release refs from the tag input, not the event name ([4ab2998](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/4ab2998e4f0241809c5880074134b54f40d2c3d9))
* drop Core's deprecated Install SOP alias from the install CLI ([#223](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/223)) ([d62d27b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d62d27bffd719af53d30fa9f9533e29baad73c8a))


### Code Refactoring

* read the report schema version through Core's own API ([#222](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/222)) ([bfbc8ff](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/bfbc8ffc92414f6e1a2ff747b6cbbf0fd443eff1))


### Documentation

* add the generated DCC-MCP host matrix pointer ([#224](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/224)) ([d4117fd](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d4117fd7285c3ca4bb5ccdbb3e6d7954a84d2af9))

## [0.2.15](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.14...v0.2.15) (2026-10-01)


### Bug Fixes

* **ci:** install package in editable mode before release tests ([85f99e9](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/85f99e95a8a5dd41e480d327fd32727603cf8fa2))
* **geometry-io:** align the scene timeline with the FBX file before importing ([9481031](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/94810313de72361be63f03d1ad463f1d4e5b51ce))

## [0.2.14](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.13...v0.2.14) (2026-09-23)


### Features

* **lighting:** add Arnold, Corona, and photometric light providers with verified writes ([8b912b8](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/8b912b8bbb90c3ed23b8e913d980a32debe6cdfa))
* **scene,display:** add selection sets, group lifecycle, and layer properties ([#205](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/205)) ([3c6011b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/3c6011bd42c208930bad062eaf6ba9393ab83bb5))
* **scene:** add hierarchy, instance, dependency, and unified scene query tools ([#202](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/202)) ([b0da8f4](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/b0da8f4dd2b0a25599955637c3b5e4b16a12d2c0))
* **viewport,render:** frame buffer capture, agent viewport, render signals, and V-Ray IPR ([#209](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/209)) ([6a7d8f3](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/6a7d8f3d582b6263a153d46e783f5cb0598aa094))


### Bug Fixes

* **display:** catch TypeError for scalar layer color values ([#207](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/207)) ([6e12e2c](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/6e12e2c2d2d0b8d2f901ec1d82a2bc7eba7987df))
* **install:** follow Core's published Install SOP schema document ([#210](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/210)) ([0372482](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/03724821a03920358c4868c45a0d85ef937597b5))
* **materials,render:** verify every write instead of reporting silent success ([39db8d7](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/39db8d75e7f32ff8340a69fc5a86259688bd2669))

## [0.2.13](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.12...v0.2.13) (2026-09-21)


### Bug Fixes

* **mesh-ops:** invalidate edge counts after delete_faces ([#199](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/199)) ([e9a66d0](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e9a66d07344ae3a80e0fa7b775e960f539ba0d0b))

## [0.2.12](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.11...v0.2.12) (2026-09-21)


### Features

* **mesh-ops:** add Editable Poly component modelling tools ([#196](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/196)) ([a067f76](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/a067f765c479a607d85f06127149a7cd67b478bc))


### Bug Fixes

* **loft:** omit the shape count pair when no baseline was measured ([f17e470](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/f17e470acfd0e8d5744adca663b97c44b5f49710))

## [0.2.11](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.10...v0.2.11) (2026-09-21)


### Features

* add spline, curve-model, loft, and boolean modelling tools ([ebef538](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/ebef53871baca7136b9ab4d3d60e661cd25a743a))

## [0.2.10](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.9...v0.2.10) (2026-09-20)


### Features

* add atomic scene_patch batch node edits in one undo step ([#191](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/191)) ([4639cb4](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/4639cb411e780b330981a9536214cf03b11661b2))

## [0.2.9](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.8...v0.2.9) (2026-09-20)


### Features

* add external .max file inspect, search, and merge tools ([#188](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/188)) ([7ed2633](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/7ed263397a067d33ee52311e7adf80db4edb824c))


### Bug Fixes

* use batch_call undo granularity for merge_from_file and document it ([#190](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/190)) ([c8ecb75](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/c8ecb758b9727edfbba9fca761174871b79fda7e))

## [0.2.8](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.7...v0.2.8) (2026-09-19)


### Features

* add verified undo and redo tools with destructive-tool undo metadata ([#185](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/185)) ([3d85ce7](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/3d85ce73c2650ed5c469406a0a57b1cfd1e38d4d))

## [0.2.7](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.6...v0.2.7) (2026-09-19)


### Features

* add generic object property access and batch operations ([#182](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/182)) ([5c9be1f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5c9be1fa85f6fb0c5e23b0c0e5bbbb3860524b09))

## [0.2.6](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.5...v0.2.6) (2026-09-19)


### Features

* add general modifier stack CRUD tools ([8691ede](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/8691ede6854d1d7d437b3e88cae130445c531075))

## [0.2.5](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.4...v0.2.5) (2026-09-19)


### Features

* add V-Ray materials, texture-set wiring, lights, and HDRI controls ([#178](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/178)) ([6a4da89](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/6a4da897d40cb2f5a94aac60dfe5b88041e9022c))


### Code Refactoring

* drop the jsonschema runtime dependency ([#179](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/179)) ([6e2f9eb](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/6e2f9ebec8f6aa8d38b86aef652d8f2d2d9761b3))

## [0.2.4](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.3...v0.2.4) (2026-09-14)


### Bug Fixes

* harden MZP installer path handling ([ec23fd3](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/ec23fd307aa050405bac2d4e7198396051ecd092))
* make viewport capture durable via atomic temp-file write ([#177](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/177)) ([5597d86](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5597d86ff05fc3bb916027cd8ad5561186507c64))
* report partial geometry imports and incomplete exports ([2998c25](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2998c250fe4888d1a7aad830b081968cb5ac4a14))
* restore zero-dependency Python 3.7 payload ([56a6558](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/56a6558413bfdfdbc61202adbdb831f97360686d))

## [0.2.3](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.2...v0.2.3) (2026-08-27)


### Features

* add 3ds Max install lifecycle ([adcf333](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/adcf3331abf78856ca975ae286315b1ff4b1122d))


### Bug Fixes

* bind install ownership commits ([7f2b296](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/7f2b296481e826bb85a6cfd3c1a088754653a0f3))
* bind install receipt identities ([0566298](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/05662989d641f6e616bf7901b23de8af0064082a))
* bind install rollback file identity ([580b00f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/580b00fdeb4ecb9c8b30847daea22fbfe8584014))
* bind package mutations to physical ownership ([b6b85f1](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/b6b85f1f6a79411ea4830eb6aada9727687a4775))
* bind package ownership to pip mutation ([2d9d021](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2d9d02139cb851d5e691f68d7857f4958a0bb67d))
* bind package rollback ownership ([08217c1](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/08217c11e08d246a557d5dd85ff22da4cc36a7b2))
* bind uninstall rollback to worker evidence ([d0d45f8](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d0d45f8959107523264ec0522e62b40eed24dd27))
* capture install ownership in target worker ([b70afd8](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/b70afd85da0d4777c5506ee8ab6703089ed754b8))
* close installer recovery ownership gaps ([eee0f10](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/eee0f10503514a3f8b584772281d7f91582793d3))
* harden install lifecycle recovery ([76e82f3](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/76e82f30f60c446b97c3c1c0b7db72d9e3aa6613))
* harden package ownership recovery ([119ba91](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/119ba913ee6f648f6df879d01905f992d1a9bc24))
* isolate install receipt ownership ([e9a7c72](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e9a7c7262d93a6a5bfe271d22f003733770dfeed))
* make install ownership commits atomic ([593470e](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/593470ee4ae9c9cfad7833941ce22fffd9f94e70))
* make install recovery ownership durable ([7b298ac](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/7b298ac52fdcfbe2e59ea9aa58d377d9dc7c919d))
* preflight dry-run ownership ([dae3c20](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/dae3c20e2e9c6a77127fe963dacc95733b6b581d))
* recover installer publication boundaries ([d54f827](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d54f827cd624b8d61491f2fd02948dc50fd0c8cb))
* recover interrupted installer ownership ([2e0f4cd](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2e0f4cd0a31206eef6f8e51a40798534d55097cd))
* reject aliased package payloads ([00547c1](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/00547c1c3c8975bc1ee013b45153597a8483a982))
* verify install rollback recovery ([7304ff8](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/7304ff86bf3ad9fd3030ee67c4096502889882e4))

## [0.2.2](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.1...v0.2.2) (2026-08-24)


### Features

* add typed animation and rigging workflows ([#160](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/160)) ([a7a35f1](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/a7a35f1ed18591074b415f7829406df2c5adbb8e))
* add typed lathe profile tool ([#162](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/162)) ([e545dbc](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e545dbce8543424e2d2995b4ce6a3bb257cdc20f))
* add verified render display transforms ([#161](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/161)) ([5f98746](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5f9874688bb34c3237823db9444f38a78a34e9f3))
* add verified scene lifecycle tools ([#159](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/159)) ([8bf0c77](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/8bf0c77294550f3fcd5d1c63b106ad679112527e))


### Bug Fixes

* route feedback through the Core gateway ([#158](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/158)) ([179b9fd](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/179b9fdeb4508bd1a4edcee4772b3051afe1eff8))
* share execute_python namespace ([#157](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/157)) ([b5bc57f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/b5bc57f523695dd8075e031967f2c921ed52ce79))
* use verified Arnold lookdev lights ([#163](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/163)) ([cc242f9](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/cc242f98000bd0bba247eed952cb09384d52caa6))
* verify lathe rollback by node handle ([#166](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/166)) ([ddfc585](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/ddfc585c66f3f00c997b0055273563be350863c8))

## [0.2.1](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.2.0...v0.2.1) (2026-08-13)


### Bug Fixes

* **materials:** preserve normal maps and projected UV discovery ([#146](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/146)) ([967345b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/967345b3eca71d792bd249459a3271914bd4c810))
* **materials:** use native Physical Material bump slot ([#148](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/148)) ([e5b7b9d](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e5b7b9daee18b95daf7b2a07ad4cc9d9e240cc92))

## [0.2.0](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.40...v0.2.0) (2026-08-12)


### ⚠ BREAKING CHANGES

* migrate UI Control to dcc-cua 0.4.0 ([#143](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/143))

### Features

* migrate UI Control to dcc-cua 0.4.0 ([#143](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/143)) ([75a1c04](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/75a1c040c55cd563a6638c7c85ed87d2e17f66f4))


### Bug Fixes

* support sidecar skill loading ([#145](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/145)) ([5707227](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5707227cd09ffd7c150a84ce4fc97b189f46b678))


### Documentation

* refine README agent workflow ([c42210f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/c42210f50f0dcbadcea1704310a6adf9dc41ec3f))

## [0.1.40](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.39...v0.1.40) (2026-08-06)


### Features

* add ocio lookdev turntable controls ([0f75830](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/0f7583030d64100b5d57f34052d757d52fcabb31))
* key native HDRI rotation ([83e51ba](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/83e51ba09e5cf8e4e8d366186f286ce9846a228a))
* **menu:** implement support for new CUI menu system in 3ds Max 2025+ ([8bed811](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/8bed811c88ffc1685c42a4465b2eb3b5423c722e))

## [0.1.39](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.38...v0.1.39) (2026-07-24)


### Features

* **menu:** unified menu structure with Copy Instance ID and About DCC MCP ([5334921](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5334921d5f4ae6e7cce8e5725b02c1e2462d6218))


### Bug Fixes

* rename AppUiPolicy -&gt; UiControlPolicy and AppUiAuditRecord -&gt; UiControlAuditRecord ([eaa66c6](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/eaa66c6e84f6c9942bd5b79f1802027152211005))

## [0.1.38](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.37...v0.1.38) (2026-07-20)


### Bug Fixes

* align adapter contracts and branding ([#134](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/134)) ([73e8d54](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/73e8d54f5452c9b6f514c5ad00637edf46de6150))

## [0.1.37](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.36...v0.1.37) (2026-07-16)


### Bug Fixes

* use OS-assigned MCP instance ports ([#132](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/132)) ([7ed65aa](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/7ed65aaeedb42a555637a6a9b703f811e51f42a1))

## [0.1.36](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.35...v0.1.36) (2026-07-14)


### Features

* add Arnold USD procedural tool ([#131](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/131)) ([88a6572](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/88a65728d6b28324b2460faa98f183467b93230d))


### Bug Fixes

* align 3ds Max render runtime contracts ([#129](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/129)) ([5aacbaa](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5aacbaa7e7fe5d070fa4fb279e92e7c7f3155faa))

## [0.1.35](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.34...v0.1.35) (2026-07-13)


### Bug Fixes

* preserve created Max resources across tools ([77b44eb](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/77b44eb722c2bd5f5106e822892781810c5b8220))

## [0.1.34](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.33...v0.1.34) (2026-07-13)


### Bug Fixes

* preserve materials and key transforms ([#125](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/125)) ([0fe70a7](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/0fe70a714ed009e385bd3524f64ebeb9aaa43c7c))

## [0.1.33](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.32...v0.1.33) (2026-07-12)


### Bug Fixes

* route direct calls through Max UI dispatcher ([#123](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/123)) ([21e106d](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/21e106d378421d8baf69876461ba0042e81ba9e8))

## [0.1.32](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.31...v0.1.32) (2026-07-08)


### Bug Fixes

* avoid py37 core payload on modern 3ds Max Python ([7ca44fb](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/7ca44fb2f082996d4385b075dba8977a16e5831e))

## [0.1.31](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.30...v0.1.31) (2026-07-03)


### Features

* add Qt-backed app_ui interactive closed loop for 3ds Max ([c1ff34b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/c1ff34bfccdcc2ba8e02a15137a3bd3ea0484ba4))


### Bug Fixes

* handle MAXScript unit type name literals (#inches) in get_scene_info ([053efc1](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/053efc1a016dd5b7cf389ba953f86fb7d60791b4))
* update test assertion for normalized lowercase unit names ([601ea5f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/601ea5fb02ca20355d8dfa4eb753b26a9a616f9e))

## [0.1.30](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.29...v0.1.30) (2026-06-24)


### Features

* add 3dsmax-asset-import, 3dsmax-lookdev skills and enhance 3dsmax-render ([75a3f88](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/75a3f883a2a9ad4af765d042f512c7554037ba19))

## [0.1.29](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.28...v0.1.29) (2026-06-22)


### Bug Fixes

* launch 3dsmax sidecar detached ([8d4ac50](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/8d4ac504bae55a8a351b0b1d3667badd9423d043))

## [0.1.28](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.27...v0.1.28) (2026-06-21)


### Features

* add 3dsmax-asset-source skill for cross-DCC asset search ([a74688b](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/a74688bfb836529cf60d080760f8c4a169cf051b))

## [0.1.27](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.26...v0.1.27) (2026-06-20)


### Features

* add 3dsmax import-to-scene skill ([2baa0dc](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2baa0dcd384efa00a957b623b8f1dff658d0abbd))
* add 3dsmax import-to-scene skill ([8507236](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/8507236c1deb520d291cf86ae367d8886bca6f0b))
* add 3dsmax import-to-scene skill ([#107](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/107)) ([2baa0dc](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2baa0dcd384efa00a957b623b8f1dff658d0abbd))

## [0.1.26](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.25...v0.1.26) (2026-06-18)


### Bug Fixes

* use qt sidecar runtime for 3dsmax ([a4e9ee0](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/a4e9ee0f7755e6305fcdeacc00770acc2fd7eb62))

## [0.1.25](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.24...v0.1.25) (2026-06-18)


### Bug Fixes

* move local userMacrosDir = getDir #userMacros to BEFORE all try blocks, matching the pattern in menu.py:_remove_menu_script(). ([1ef1500](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/1ef150023f4859adff744647de318ff9e8fffc9a))
* move MAXScript local declaration to top in startup template ([#102](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/102)) ([1ef1500](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/1ef150023f4859adff744647de318ff9e8fffc9a))

## [0.1.24](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.23...v0.1.24) (2026-06-17)


### Bug Fixes

* move MAXScript local declaration to top in menu.py ([5e4bde4](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5e4bde46ff93c88ac61bcde3174a0705c2b27003))

## [0.1.23](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.22...v0.1.23) (2026-06-17)


### Bug Fixes

* bump to Beta stability, align core dependency with Maya release train ([f60d7f1](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/f60d7f1d1bf72b11ce79bb25c1383b5415e0009c))

## [0.1.22](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.21...v0.1.22) (2026-06-13)


### Bug Fixes

* repair 3dsmax batch dispatcher ([071096c](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/071096c41522b0212b5d5a1692cd0aea2c83f851))

## [0.1.21](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.20...v0.1.21) (2026-06-09)


### Bug Fixes

* replace env var check with HTTP health check, dedup payload cleanup messages ([b98a92f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/b98a92f3f124546b5b6024871480c80010742624))

## [0.1.20](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.19...v0.1.20) (2026-06-09)


### Bug Fixes

* use QtHostTimerAdapter as primary timer for MaxUiPump ([39637c3](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/39637c339ed0b52ae24cf2d452fdea8ca9683cfc))

## [0.1.19](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.18...v0.1.19) (2026-06-09)


### Bug Fixes

* **pump:** add singleton guard and proper uninstall for .NET Timer lifecycle ([3302f08](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/3302f08d633bdd317d9a24c9fc1c1ee75fbfb0e3))
* **pump:** add singleton guard and proper uninstall for .NET Timer lifecycle ([d2aea45](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/d2aea45a03042da0f60548bf1cbb6b09334d00fd))
* **pump:** add singleton guard and proper uninstall for .NET Timer lifecycle ([#89](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/89)) ([3302f08](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/3302f08d633bdd317d9a24c9fc1c1ee75fbfb0e3))

## [0.1.18](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.17...v0.1.18) (2026-06-09)


### Bug Fixes

* fallback default_thread_affinity to "any" when MaxUiPump install fails ([48a02e9](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/48a02e92784fe528760e7f78ea9a7590fda2d7a1))
* **test:** mock pump.install() to return True, add degradation test ([0b0f548](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/0b0f548721ecf175f1c1b97ee99ddc1e89a94990))

## [0.1.17](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.16...v0.1.17) (2026-06-08)


### Code Refactoring

* **max:** convert register_builtin_actions to shared phase pipeline ([22f0eee](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/22f0eee8fd67692a1c6f05f55981589285e07902))

## [0.1.16](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.15...v0.1.16) (2026-06-06)


### Bug Fixes

* update justfile max-install-core-win to use dcc-mcp-core&gt;=0.18.7 ([cde6bbe](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/cde6bbe845ff12cda4835de122b17352f543d032))

## [0.1.15](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.14...v0.1.15) (2026-06-06)


### Bug Fixes

* **ci:** isolate workflow_dispatch from push concurrency in release workflow ([5b42de4](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5b42de4e079e9dec6ff545e035cf88ebe2542467))
* **ci:** isolate workflow_dispatch from push concurrency in release workflow ([2e59c01](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/2e59c01ec27c9103b85ff65c7b7240a0d69d337c))

## [0.1.14](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.13...v0.1.14) (2026-06-06)


### Bug Fixes

* align 0.18.2 docs and dev install references ([dbd500d](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/dbd500d8e5e04c3e7c0a9eb51a051e06c05d159c))
* update three-state to six-state readiness references ([70be049](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/70be04979b2ce9c3a19ccd76a8fd14ef4fc7bb60))
* update three-state to six-state readiness references in llms-full.txt and server.py ([671ac8c](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/671ac8ccb4e59a3028524103fded74c113a5b226))


### Documentation

* refresh 0.18.2 runtime and sidecar references ([#72](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/72)) ([ea26396](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/ea263961064e7597f49035dcd4ad5830642a1324))

## [0.1.13](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.12...v0.1.13) (2026-06-06)


### Features

* align 3ds Max adapter to dcc-mcp-core==0.17.56 / dcc-mcp-server==0.17.56 ([#71](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/71)) ([07da04e](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/07da04e92d83112d89722ff866dd2ae90f556f68))


### Documentation

* add AI agent docs (AGENTS.md, llms.txt, llms-full.txt, CLAUDE.md, GEMINI.md) ([541e4a8](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/541e4a82262724d934a2ab5bd4c74b7f4589f56e))

## [0.1.12](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.11...v0.1.12) (2026-06-03)


### Features

* **setup:** install 3dsmax startup hook ([44e8032](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/44e8032733b529c1d3b5de8792ff7cff95dd9658))


### Documentation

* **setup:** use absolute install skill paths ([3ab5984](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/3ab5984f39a5781de72dd84f8bb3735d8cadec87))

## [0.1.11](https://github.com/dcc-mcp/dcc-mcp-3dsmax/compare/v0.1.10...v0.1.11) (2026-06-03)


### Features

* add intelligent recall metadata to all 15 bundled 3ds Max skills ([1cde52a](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/1cde52abcd91a95935f5e40329dd2e51fffb56f6)), closes [#52](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/52)
* add intelligent recall metadata to all 15 bundled 3ds Max skills ([74b71b4](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/74b71b4fd932290ab6699e613d724543058ff5c5)), closes [#52](https://github.com/dcc-mcp/dcc-mcp-3dsmax/issues/52)
* **sidecar:** use core launch lifecycle contract ([e20ea8f](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/e20ea8f10e0e47b507ee8825549f7cc4b6a930c4))


### Bug Fixes

* add remove_menu() to clean up DCC MCP menu on uninstall ([cb75f48](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/cb75f48a5922c0870c4141282ce3d66f40d41619))
* correct role/risk misclassifications and populate produces/targets metadata ([853d12e](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/853d12e13ec57955cbf50aa2e22ec3de9caf8423))
* correct role/risk misclassifications and populate produces/targets metadata ([5f29e23](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/5f29e23920ee4ecece358e220dbe42a168ab9b7b))
* delete persisted .mcr files in remove_menu for permanent macro removal ([a179d5c](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/a179d5c0f6ee1aaf40d797f297331a82af416e9f))


### Documentation

* add image to README ([7390bcd](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/7390bcda6a219aaba1abfd6dec3965bbe253a49a))
* add readme screenshot image ([4bcaabc](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/4bcaabce04461c2ed6bfe95b8ecef5e5bc6a3fd9))
* make readme hero image responsive with direct asset link ([11c9370](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/11c9370fc41056f977ae07b87e558dc734f2011e))
* refine README hero sizing and bilingual intro ([913e75a](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/913e75aeb9a09c0742fce8c31f26e0585a049de9))
* refresh README layout with responsive hero section ([93fa0fa](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/93fa0fa1fd59c22da34281202a0b24089440d9b2))
* rename readme screenshot asset to formal name ([aca67cd](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/aca67cd478d3357e247a3f44e65b9755edd9dd51))
* tune hero image sizing for responsive README layout ([09c658c](https://github.com/dcc-mcp/dcc-mcp-3dsmax/commit/09c658c5b60b741ebc3bb919983ce32ccda76ffc))

## [0.1.10](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.9...v0.1.10) (2026-06-01)


### Bug Fixes

* resolve [#50](https://github.com/loonghao/dcc-mcp-3dsmax/issues/50) — prevent ValueError when both dispatcher and execution_bridge are passed ([ae4e7fa](https://github.com/loonghao/dcc-mcp-3dsmax/commit/ae4e7fa6fee1e5641f6249bb03f83ee1c1483fdc))

## [0.1.9](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.8...v0.1.9) (2026-05-29)


### Features

* add latest dcc-mcp-core integrations, new skills, and agent install ([14107c8](https://github.com/loonghao/dcc-mcp-3dsmax/commit/14107c8c4a3a3b012bc7fa3d2b056188873b65ca))
* latest dcc-mcp-core integrations, new skills + agent install ([11bba84](https://github.com/loonghao/dcc-mcp-3dsmax/commit/11bba84263507554629e3ceb973deeb38bf7d0a1))
* latest dcc-mcp-core integrations, new skills + agent install ([#54](https://github.com/loonghao/dcc-mcp-3dsmax/issues/54)) ([11bba84](https://github.com/loonghao/dcc-mcp-3dsmax/commit/11bba84263507554629e3ceb973deeb38bf7d0a1))


### Bug Fixes

* normalize status→success in _run_skill_script, fix test/server API mismatches ([6148bfe](https://github.com/loonghao/dcc-mcp-3dsmax/commit/6148bfefab4222953fb0b1c943e345d755317156))

## [0.1.8](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.7...v0.1.8) (2026-05-26)


### Features

* add asset readiness validation tools ([f62fc82](https://github.com/loonghao/dcc-mcp-3dsmax/commit/f62fc82f6ec221dfef8d59476247b3bc4ec0b59f)), closes [#29](https://github.com/loonghao/dcc-mcp-3dsmax/issues/29)
* add camera lighting tools ([02f8ae1](https://github.com/loonghao/dcc-mcp-3dsmax/commit/02f8ae1f2b03a425245fae607f4245502312529b)), closes [#31](https://github.com/loonghao/dcc-mcp-3dsmax/issues/31)
* add display metadata tools ([ea49078](https://github.com/loonghao/dcc-mcp-3dsmax/commit/ea4907800422d80c93d10ccfeb0d6d10fb552bbf)), closes [#30](https://github.com/loonghao/dcc-mcp-3dsmax/issues/30)
* add geometry import export tools ([e2ce27b](https://github.com/loonghao/dcc-mcp-3dsmax/commit/e2ce27bf832ce0a915e7aecb48c085e711f50b66)), closes [#22](https://github.com/loonghao/dcc-mcp-3dsmax/issues/22)
* add mesh cleanup normal tools ([a33b791](https://github.com/loonghao/dcc-mcp-3dsmax/commit/a33b79108d6aef24e40311fdbacfd5c051d93cb2)), closes [#23](https://github.com/loonghao/dcc-mcp-3dsmax/issues/23)
* add render viewport tools ([2bc778e](https://github.com/loonghao/dcc-mcp-3dsmax/commit/2bc778ed0f6b54a0d0dbf437e782074317d07aa8)), closes [#26](https://github.com/loonghao/dcc-mcp-3dsmax/issues/26)
* add rigging deformer tools ([dcac64b](https://github.com/loonghao/dcc-mcp-3dsmax/commit/dcac64b6ed1628cb669f03b6c1f286fd54e99190)), closes [#28](https://github.com/loonghao/dcc-mcp-3dsmax/issues/28)
* add safe scripting introspection tools ([4f57e41](https://github.com/loonghao/dcc-mcp-3dsmax/commit/4f57e4157492093795f1e60f0f68da8556027d47)), closes [#20](https://github.com/loonghao/dcc-mcp-3dsmax/issues/20)
* add uv atlas tools ([52af40d](https://github.com/loonghao/dcc-mcp-3dsmax/commit/52af40da407d3ab1a55991f9ed5d035a4cbcd3e6)), closes [#24](https://github.com/loonghao/dcc-mcp-3dsmax/issues/24)
* expand animation timeline tools ([42e3944](https://github.com/loonghao/dcc-mcp-3dsmax/commit/42e39442fe03d87b952a4868674d378910b84821)), closes [#27](https://github.com/loonghao/dcc-mcp-3dsmax/issues/27)
* expand material map tools ([ef033f7](https://github.com/loonghao/dcc-mcp-3dsmax/commit/ef033f78d06c2f698ce38912262601c0099fabc5)), closes [#25](https://github.com/loonghao/dcc-mcp-3dsmax/issues/25)
* expand scene object management tools ([1a1768b](https://github.com/loonghao/dcc-mcp-3dsmax/commit/1a1768b94e05833584e004330eff0a3334323635)), closes [#21](https://github.com/loonghao/dcc-mcp-3dsmax/issues/21)


### Bug Fixes

* align 3dsmax core 0.17.34 ([618599f](https://github.com/loonghao/dcc-mcp-3dsmax/commit/618599fd43335cb481521e72a69858f955e78caf)), closes [#17](https://github.com/loonghao/dcc-mcp-3dsmax/issues/17) [#18](https://github.com/loonghao/dcc-mcp-3dsmax/issues/18)
* use core dispatcher abstractions for 3ds Max ([efb3930](https://github.com/loonghao/dcc-mcp-3dsmax/commit/efb3930a893ad12f2b6abde3234f0d72b7d02205))

## [0.1.7](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.6...v0.1.7) (2026-05-23)


### Bug Fixes

* align 3dsmax runtime defaults ([616bcbc](https://github.com/loonghao/dcc-mcp-3dsmax/commit/616bcbc3cb61144d76f83e001b2dc89587c514c2))
* restore 3dsmax runtime startup ([72d9e8d](https://github.com/loonghao/dcc-mcp-3dsmax/commit/72d9e8d84cd1eefcc7820743a26de8febcb14349))


### Code Refactoring

* template mzp scripts ([84082b6](https://github.com/loonghao/dcc-mcp-3dsmax/commit/84082b68fec456a2e53730119855a66b23241d81))

## [0.1.6](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.5...v0.1.6) (2026-05-23)


### Bug Fixes

* clean install lifecycle and autostart sidecar ([17eb473](https://github.com/loonghao/dcc-mcp-3dsmax/commit/17eb4738f30c1906c7d965e13b590e93ac6a1fd8))

## [0.1.5](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.4...v0.1.5) (2026-05-23)


### Bug Fixes

* surface 3dsmax sidecar diagnostics ([38e319b](https://github.com/loonghao/dcc-mcp-3dsmax/commit/38e319b2716e65c030e410fdbac9c31d39446df5))

## [0.1.4](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.3...v0.1.4) (2026-05-22)


### Features

* support versioned installer bootstrap ([230dcab](https://github.com/loonghao/dcc-mcp-3dsmax/commit/230dcabbbf09b97bd7902b97d30647acf31cb6d9))

## [0.1.3](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.2...v0.1.3) (2026-05-21)


### Features

* support install and uninstall actions in mzp drag dialog ([0600579](https://github.com/loonghao/dcc-mcp-3dsmax/commit/060057904d2f416852623336e6eb4086e92c6862))


### Bug Fixes

* stop sidecar before mzp uninstall ([b8b5c70](https://github.com/loonghao/dcc-mcp-3dsmax/commit/b8b5c704cd17040fc4fe3abe03f1221fff8dc55f))

## [0.1.2](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.1...v0.1.2) (2026-05-20)


### Features

* align 3dsmax sidecar with latest core ([a626fa0](https://github.com/loonghao/dcc-mcp-3dsmax/commit/a626fa06d7f0368401c4666d4b4459b0bc5aafa0))


### Bug Fixes

* tighten 3dsmax sidecar startup ([3b78607](https://github.com/loonghao/dcc-mcp-3dsmax/commit/3b78607c38a52f644176c7ef2415fa147447a4a6))

## [0.1.1](https://github.com/loonghao/dcc-mcp-3dsmax/compare/v0.1.0...v0.1.1) (2026-05-17)


### Features

* add max-dev-build-link-core-win (align with Maya/Blender) ([de06a52](https://github.com/loonghao/dcc-mcp-3dsmax/commit/de06a521352862aba5bcabe08905c80bef3db281))
* align with dcc-mcp-core 0.17.2 API (add diagnostics/execution options) ([2d220ad](https://github.com/loonghao/dcc-mcp-3dsmax/commit/2d220ad00fe4c85168764af3ca32372774b8557e))
* initial 3ds max adapter ([e3f2175](https://github.com/loonghao/dcc-mcp-3dsmax/commit/e3f2175a5faa124b74f9bf0d37d29bed9be4a034))

## [0.1.0] - 2026-05-16

### Added
- Initial release of dcc-mcp-3dsmax
- Basic MCP server implementation for 3ds Max
- Version detection via `pymxs.runtime.maxVersion()`
- Skill management (discover, load, unload)
- Environment variable configuration
- Basic API helpers for skill development
- Example `3dsmax-scene` skill
