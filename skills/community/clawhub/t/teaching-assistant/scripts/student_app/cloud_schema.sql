-- ============================================================
-- 在线刷题应用 · 云数据库结构（从零复现）
-- 平台：WorkBuddy cloud-service，PostgreSQL
-- 来源：与线上实例结构逐条核对一致（2026-12-17 实测）
-- 执行入口：cloud-service 的 workbuddy_cloudservice_db_exec_sql
--   mode=migrate 建表/RLS/函数；mode=write 灌数据；一次一条语句
--   字段含引号/换行时用 sqlBase64 传编码，避免转义出错
-- 安全模型（重要，别改）：
--   students 不建任何 SELECT 策略——前端绝不许拉全班名单。
--   只暴露 get_student(sid6,name) 这个 SECURITY DEFINER 函数做精确匹配，
--   学生输错一个字就拿不到数据。attempts/asks 匿名可写、可读（仅存练习行为，无隐私）。
-- ============================================================

-- ---------- 1. 学生档案表（敏感：只经函数精确读取）----------
CREATE TABLE public.students (
  sid6        text PRIMARY KEY,
  name        text NOT NULL DEFAULT '',
  avg         numeric,
  min_score   numeric,
  max_score   numeric,
  submit      integer,
  complete    integer,
  sign        integer,
  sign_total  integer,
  level       text,
  overall     numeric,
  focus       jsonb,
  missing     jsonb,
  created_at  timestamptz NOT NULL DEFAULT now()
);
-- 开 RLS，但不建任何策略：anon/authenticated 直接 select 会得到空集/拒绝
ALTER TABLE public.students ENABLE ROW LEVEL SECURITY;
-- 不给 anon/authenticated 授 SELECT，杜绝拖库；函数以创建者身份绕过 RLS
GRANT EXECUTE ON FUNCTION public.get_student(text, text) TO anon, authenticated;

-- 精确匹配函数（SECURITY DEFINER：以建表者身份读，绕过 students 的 RLS）
CREATE OR REPLACE FUNCTION public.get_student(p_sid6 text, p_name text)
RETURNS TABLE(sid6 text, name text, avg numeric, min_score numeric, max_score numeric,
              submit integer, complete integer, sign integer, sign_total integer,
              level text, overall numeric, focus jsonb, missing jsonb)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path TO public
AS $function$
  SELECT s.sid6, s.name, s.avg, s.min_score, s.max_score, s.submit, s.complete,
         s.sign, s.sign_total, s.level, s.overall, s.focus, s.missing
  FROM students s WHERE s.sid6 = p_sid6 AND s.name = p_name LIMIT 1
$function$;

-- 灌数据（mode=write）：一条一个学生，focus/missing 是 JSON 数组字符串
-- INSERT INTO public.students (sid6,name,avg,min_score,max_score,submit,complete,sign,sign_total,level,overall,focus,missing)
-- VALUES ('学号后6位','学生姓名',83.0,55,98,7,7,8,8,'优秀',0.82,
--         '[{"module":"神经网络基础","w":0.5,"why":"班级最弱"}]'::jsonb, '[]'::jsonb);
-- 批量灌库可由 scripts/seed_students.py 读 plan_students.json 生成上面这些 INSERT。

-- ---------- 2. 练习记录表（匿名可写：只记答题行为）----------
CREATE TABLE public.attempts (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  sid6        text NOT NULL,
  qid         text NOT NULL,
  work        text,
  module      text,
  type        text,
  correct     boolean,
  answer      text,
  created_at  timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.attempts ENABLE ROW LEVEL SECURITY;
GRANT SELECT, INSERT ON TABLE public.attempts TO authenticated, anon;
DROP POLICY IF EXISTS attempts_read ON attempts;
CREATE POLICY attempts_read ON attempts FOR SELECT TO authenticated, anon USING (true);
DROP POLICY IF EXISTS attempts_write ON attempts;
CREATE POLICY attempts_write ON attempts FOR INSERT TO authenticated, anon WITH CHECK (true);

-- ---------- 3. AI 答疑记录表（匿名可写：限次统计用）----------
CREATE TABLE public.asks (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  sid6        text NOT NULL,
  q           text NOT NULL,
  a           text,
  created_at  timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.asks ENABLE ROW LEVEL SECURITY;
GRANT SELECT, INSERT ON TABLE public.asks TO authenticated, anon;
DROP POLICY IF EXISTS asks_read ON asks;
CREATE POLICY asks_read ON asks FOR SELECT TO authenticated, anon USING (true);
DROP POLICY IF EXISTS asks_write ON asks;
CREATE POLICY asks_write ON asks FOR INSERT TO authenticated, anon WITH CHECK (true);

-- ---------- 验收 ----------
-- list_tables：三表 RLS 均开
-- list_rls：attempts/asks 各有 read+write 两条策略；students 无策略（关键）
-- 前端实测：输对姓名+学号 -> 出方案；只 select * from students -> 拿不到（无策略）
