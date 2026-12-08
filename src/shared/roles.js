// Owner: Sarwar. Helpers for menus and screens. The BACKEND still decides what is allowed.
export const isStudent = (u) => u?.category === 'student'
export const isProfessional = (u) => u?.category === 'professional'
export const isStaff = (u) => !!u && u.staffRole && u.staffRole !== 'none'
