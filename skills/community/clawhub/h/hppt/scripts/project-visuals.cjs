'use strict';
// 仅在项目副本编写原创函数。JSON 只能按名称选择，不执行其中的代码。
exports.art = Object.create(null); // (slide, escape) => SVG 内部图元，viewBox 0 0 600 460
exports.scene = Object.create(null); // (THREE, ratio) => {scene,camera,update(dt),opacity?}，独立函数
Object.assign(exports.scene,require('./exhibit-scenes.cjs'));
