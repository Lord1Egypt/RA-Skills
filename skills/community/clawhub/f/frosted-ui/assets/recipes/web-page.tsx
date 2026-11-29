'use client'

import { useRef, useState, type FormEvent } from 'react'
import { FrostedProvider, useFrostedPreferences, type Theme } from '@frosted-ui/runtime'
import { FrostedField } from '@frosted-ui/field'
import { tokens } from '@frosted-ui/tokens'
import { Button } from '@frosted-ui/web/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@frosted-ui/web/card'
import { Field, FieldDescription, FieldError, FieldLabel } from '@frosted-ui/web/field'
import { Input } from '@frosted-ui/web/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@frosted-ui/web/select'
import { Switch } from '@frosted-ui/web/switch'
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@frosted-ui/web/dialog'
import { Toaster, toast } from '@frosted-ui/web/toast'
import '@frosted-ui/web/styles.css'
import './web-page.css'

const scopeLabels: Record<string, string> = { personal: '个人空间', team: '团队空间' }

// Embed this component under an existing application-level FrostedProvider.
export function FrostedPage() {
  const { theme, setTheme, paused, setPaused } = useFrostedPreferences()
  const [name, setName] = useState('我的工作空间')
  const [scope, setScope] = useState('personal')
  const [notify, setNotify] = useState(true)
  const [touched, setTouched] = useState(false)
  const [saved, setSaved] = useState<{ name: string; scope: string } | null>(null)
  const input = useRef<HTMLInputElement>(null)
  const error = touched && !name.trim() ? '请输入工作空间名称。' : undefined

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setTouched(true)
    if (!name.trim()) {
      input.current?.focus()
      return
    }
    // Replace this local state update with the product's persistence operation.
    setSaved({ name: name.trim(), scope })
    toast.success('已保存到本页', { description: '此范例不持久化，刷新后恢复初始内容。' })
  }

  return (
    <div className="fu-page">
      <a className="skip-link" href="#fu-main">跳到内容</a>
      <div className="fu-topbar-wrap">
        <header className="fu-topbar glass">
          <a className="fu-brand" href="#fu-main">工作空间</a>
          <div className="fu-actions">
            <Button variant="ghost" size="sm" aria-pressed={paused} onClick={() => setPaused(!paused)}>
              {paused ? '播放背景' : '暂停背景'}
            </Button>
            <Select value={theme} onValueChange={value => setTheme(value as Theme)}>
              <SelectTrigger className="fu-theme" aria-label="主题"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="system">跟随系统</SelectItem>
                <SelectItem value="light">浅色</SelectItem>
                <SelectItem value="dark">深色</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </header>
      </div>
      <div className="fu-shell">
        <aside className="fu-sidebar">
          <p className="fu-caption">工作空间管理</p>
          <nav aria-label="页面目录">
            <a href="#fu-settings">基本设置</a>
            <a href="#fu-display">显示偏好</a>
          </nav>
        </aside>
        <main id="fu-main" className="fu-main" tabIndex={-1}>
          <section className="fu-hero" aria-labelledby="fu-heading">
            <span className="fu-eyebrow">WORKSPACE</span>
            <h1 id="fu-heading">为日常工作留出空间。</h1>
            <p>整理常用设置，让内容与操作各得其所。</p>
            <p className="fu-caption">交互范例 · 保存仅保留在当前页面</p>
          </section>
          <form id="fu-settings" className="fu-section" onSubmit={save} noValidate>
            <div className="fu-section-heading">
              <h2>基本设置</h2>
              <p>更新名称与默认空间。</p>
            </div>
            <Card>
              <CardHeader>
                <CardTitle role="heading" aria-level={3}>工作空间资料</CardTitle>
                <CardDescription>为常用内容设置一个容易识别的名称。</CardDescription>
              </CardHeader>
              <CardContent className="fu-form-fields">
                <Field data-invalid={Boolean(error)}>
                  <FieldLabel htmlFor="fu-name">名称</FieldLabel>
                  <Input id="fu-name" ref={input} required value={name}
                    onChange={event => setName(event.target.value)} onBlur={() => setTouched(true)}
                    aria-invalid={Boolean(error)} aria-describedby={error ? 'fu-name-help fu-name-error' : 'fu-name-help'} />
                  <FieldDescription id="fu-name-help">支持中文与英文。</FieldDescription>
                  <div className="fu-error-slot">
                    {error && <FieldError id="fu-name-error">{error}</FieldError>}
                  </div>
                </Field>
                <Field>
                  <FieldLabel htmlFor="fu-scope">默认空间</FieldLabel>
                  <Select value={scope} onValueChange={setScope}>
                    <SelectTrigger id="fu-scope" className="fu-full-width"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="personal">个人空间</SelectItem>
                      <SelectItem value="team">团队空间</SelectItem>
                    </SelectContent>
                  </Select>
                </Field>
                <div className="fu-actions">
                  <Button type="submit">保存设置</Button>
                  <Dialog>
                    <DialogTrigger asChild><Button type="button" variant="outline" disabled={!saved}>查看已保存内容</Button></DialogTrigger>
                    <DialogContent>
                      <DialogHeader>
                        <DialogTitle>本页保存内容</DialogTitle>
                        <DialogDescription>这份内容仅保留在当前页面，刷新后恢复初始值。</DialogDescription>
                      </DialogHeader>
                      <dl className="fu-summary">
                        <dt>名称</dt><dd>{saved?.name}</dd>
                        <dt>默认空间</dt><dd>{saved ? scopeLabels[saved.scope] : ''}</dd>
                      </dl>
                      <DialogFooter><DialogClose asChild><Button type="button">完成</Button></DialogClose></DialogFooter>
                    </DialogContent>
                  </Dialog>
                </div>
                <p className="fu-caption" role="status">{saved ? `本页已保存：${saved.name}` : '尚未保存本页设置。'}</p>
              </CardContent>
            </Card>
          </form>
          <section id="fu-display" className="fu-section" aria-labelledby="fu-display-heading">
            <div className="fu-section-heading">
              <h2 id="fu-display-heading">显示偏好</h2>
              <p>按你的习惯控制页面提示。</p>
            </div>
            <Card>
              <CardContent className="fu-preference-row">
                <div>
                  <FieldLabel htmlFor="fu-notify">显示更新提醒</FieldLabel>
                  <p id="fu-notify-help" className="fu-caption">立即应用于当前页面。</p>
                </div>
                <Switch id="fu-notify" checked={notify} onCheckedChange={setNotify} aria-describedby="fu-notify-help" />
              </CardContent>
            </Card>
            <p className="fu-caption" role="status">{notify ? '更新提醒已显示。' : '更新提醒已隐藏。'}</p>
          </section>
          <footer className="fu-footer">留白与层次，让注意力回到内容。</footer>
        </main>
      </div>
    </div>
  )
}

// For a new application; use FrostedPage directly if the host already owns these.
export default function FrostedExample() {
  return (
    <FrostedProvider defaultTheme="system" fieldStrength={tokens.field.denseStrength} className="fu-app">
      <FrostedField />
      <FrostedPage />
      <Toaster />
    </FrostedProvider>
  )
}
