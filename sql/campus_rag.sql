/*
 Navicat Premium Data Transfer

 Source Server         : zc
 Source Server Type    : MySQL
 Source Server Version : 80013 (8.0.13)
 Source Host           : localhost:3306
 Source Schema         : campus_rag

 Target Server Type    : MySQL
 Target Server Version : 80013 (8.0.13)
 File Encoding         : 65001

 Date: 28/04/2026 15:59:59
*/

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------
-- Table structure for chat_messages
-- ----------------------------
DROP TABLE IF EXISTS `chat_messages`;
CREATE TABLE `chat_messages`  (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `kb_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `question` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `answer` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `refs_json` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `ix_chat_messages_kb_name`(`kb_name` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 3 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of chat_messages
-- ----------------------------
INSERT INTO `chat_messages` VALUES (1, '图书馆小知识', '图书馆几点闭馆?', '图书馆闭馆时间为22:00。根据开放时间说明，图书馆周一到周日每天8:00-22:00开放。', '["图书馆开放时间.docx: 图书馆开放时间是周一到周日8:00-22:00。教务处电话是 010-12345678。"]', '2026-04-27 17:41:59');
INSERT INTO `chat_messages` VALUES (2, '图书馆小知识', '我23:00可以来图书馆学习吗?', '不可以。图书馆开放时间为8:00-22:00，23:00已超出开放时间。', '["图书馆开放时间.docx: 图书馆开放时间是周一到周日8:00-22:00。教务处电话是 010-12345678。"]', '2026-04-27 17:43:06');

-- ----------------------------
-- Table structure for documents
-- ----------------------------
DROP TABLE IF EXISTS `documents`;
CREATE TABLE `documents`  (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `kb_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `content` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `size_kb` float NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `ix_documents_kb_name`(`kb_name` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 2 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of documents
-- ----------------------------
INSERT INTO `documents` VALUES (1, '图书馆小知识', '图书馆开放时间.docx', '图书馆开放时间是周一到周日8:00-22:00。教务处电话是 010-12345678。', 10.1045, '2026-04-27 17:41:31');
INSERT INTO `documents` VALUES (2, '教务处办事指南', '教务处联系方式.md', '教务处办公电话是 010-12345678。工作时间为工作日 8:30-11:30，14:00-17:00。', 0.2, '2026-04-28 16:05:00');
INSERT INTO `documents` VALUES (3, '教务处办事指南', '补考申请.md', '补考申请需在成绩公布后 5 个工作日内提交。学生需登录教务系统填写申请表，并经学院审核。', 0.2, '2026-04-28 16:05:00');
INSERT INTO `documents` VALUES (4, '宿舍与后勤', '宿舍门禁.md', '宿舍门禁时间为每日 23:00。如因实习、比赛等特殊情况晚归，需提前报备。', 0.2, '2026-04-28 16:05:00');
INSERT INTO `documents` VALUES (5, '宿舍与后勤', '后勤报修.md', '宿舍水电报修可通过后勤服务平台提交。普通故障 24 小时内响应，紧急故障优先处理。', 0.2, '2026-04-28 16:05:00');
INSERT INTO `documents` VALUES (6, '校园生活服务', '食堂营业时间.md', '第一食堂营业时间为 6:30-20:30。第三食堂营业时间为 10:00-22:00。', 0.2, '2026-04-28 16:05:00');
INSERT INTO `documents` VALUES (7, '校园生活服务', '校车安排.md', '校车工作日早高峰 7:00-8:30 每 15 分钟一班。晚高峰 17:00-18:30 每 20 分钟一班。', 0.3, '2026-04-28 16:05:00');
INSERT INTO `documents` VALUES (8, '奖助学金政策', '国家奖学金.md', '国家奖学金面向成绩优异、综合表现突出的学生。申请时间一般为每年 9 月下旬。', 0.2, '2026-04-28 16:05:00');
INSERT INTO `documents` VALUES (9, '实验室安全规范', '实验室门禁.md', '普通教学实验室门禁在 21:30 后关闭。科研实验室按项目组审批时间开放。', 0.2, '2026-04-28 16:05:00');

-- ----------------------------
-- Table structure for knowledge_bases
-- ----------------------------
DROP TABLE IF EXISTS `knowledge_bases`;
CREATE TABLE `knowledge_bases`  (
  `name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`name`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of knowledge_bases
-- ----------------------------
INSERT INTO `knowledge_bases` VALUES ('图书馆小知识', '图书馆开放时间是周一到周日 8:00-22:00。教务处电话是 010-12345678。', '2026-04-27 17:41:23');
INSERT INTO `knowledge_bases` VALUES ('教务处办事指南', '选课、成绩、补考与毕业审核常见说明。', '2026-04-28 16:05:00');
INSERT INTO `knowledge_bases` VALUES ('宿舍与后勤', '宿舍门禁、报修与后勤服务说明。', '2026-04-28 16:05:00');
INSERT INTO `knowledge_bases` VALUES ('校园生活服务', '食堂、校车与校医院服务信息。', '2026-04-28 16:05:00');
INSERT INTO `knowledge_bases` VALUES ('奖助学金政策', '奖学金与助学金政策与申请要点。', '2026-04-28 16:05:00');
INSERT INTO `knowledge_bases` VALUES ('实验室安全规范', '实验室门禁与安全规范要点。', '2026-04-28 16:05:00');

-- ----------------------------
-- Table structure for rag_chunks
-- ----------------------------
DROP TABLE IF EXISTS `rag_chunks`;
CREATE TABLE `rag_chunks`  (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `doc_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `text` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `ix_rag_chunks_doc_id`(`doc_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 1 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of rag_chunks
-- ----------------------------
INSERT INTO `rag_chunks` VALUES (1, '图书馆小知识::图书馆开放时间.docx', '图书馆开放时间是周一到周日 8:00-22:00。', '2026-04-27 17:41:31');
INSERT INTO `rag_chunks` VALUES (2, '教务处办事指南::教务处联系方式.md', '教务处办公电话是 010-12345678。工作时间为工作日 8:30-11:30，14:00-17:00。', '2026-04-28 16:05:00');
INSERT INTO `rag_chunks` VALUES (3, '宿舍与后勤::宿舍门禁.md', '宿舍门禁时间为每日 23:00。如因实习、比赛等特殊情况晚归，需提前报备。', '2026-04-28 16:05:00');
INSERT INTO `rag_chunks` VALUES (4, '校园生活服务::食堂营业时间.md', '第一食堂营业时间为 6:30-20:30。第三食堂营业时间为 10:00-22:00。', '2026-04-28 16:05:00');
INSERT INTO `rag_chunks` VALUES (5, '奖助学金政策::国家奖学金.md', '国家奖学金面向成绩优异、综合表现突出的学生。申请时间一般为每年 9 月下旬。', '2026-04-28 16:05:00');
INSERT INTO `rag_chunks` VALUES (6, '实验室安全规范::实验室门禁.md', '普通教学实验室门禁在 21:30 后关闭。科研实验室按项目组审批时间开放。', '2026-04-28 16:05:00');

-- ----------------------------
-- Table structure for rag_sessions
-- ----------------------------
DROP TABLE IF EXISTS `rag_sessions`;
CREATE TABLE `rag_sessions`  (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `session_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `line` text CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `ix_rag_sessions_session_id`(`session_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 1 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci ROW_FORMAT = Dynamic;

-- ----------------------------
-- Records of rag_sessions
-- ----------------------------

SET FOREIGN_KEY_CHECKS = 1;
