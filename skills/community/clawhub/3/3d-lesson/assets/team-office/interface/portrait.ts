import { staff, type Name } from '../learning/story'
export function portrait(name: Name) {
  const [, , shirt, skin, hair] = staff[name]
  const long = ['Fernanda', 'Mariana', 'Juliana', 'Ana'].includes(name)
  return `<svg viewBox="0 0 48 48" aria-hidden="true" class="portrait"><rect width="48" height="48" fill="${shirt}" opacity=".16"/><ellipse cx="24" cy="23" rx="14" ry="16" fill="${hair}"/>${long ? '<rect x="10" y="19" width="28" height="20" rx="5" fill="' + hair + '"/>' : ''}<ellipse cx="24" cy="50" rx="18" ry="15" fill="${shirt}"/><rect x="20" y="29" width="8" height="10" rx="4" fill="${skin}"/><ellipse cx="24" cy="23" rx="11" ry="12" fill="${skin}"/><path d="M11 23Q10 5 25 7Q38 8 37 21Q27 19 23 13Q20 20 11 23" fill="${hair}"/><g fill="#382d38"><circle cx="19.5" cy="23" r="1.25"/><circle cx="28.5" cy="23" r="1.25"/></g><path d="M21 28Q24 31 27 28" fill="none" stroke="#884239" stroke-width="1.4" stroke-linecap="round"/></svg>`
}
export const logo = `<svg viewBox="0 0 42 42" width="36" height="36" aria-hidden="true"><path d="M3 33V11Q3 5 9 5H13L13 30Q13 37 6 37H3Z" fill="#19af92"/><path d="M29 36V12Q29 5 36 5H39V30Q39 37 32 37Z" fill="#19af92"/><path d="M3.5 8Q5 5 10 5H13L38 33Q36 37 31 37H28Z" fill="#10655e"/></svg>`
