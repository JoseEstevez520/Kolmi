import { createRouter, createWebHistory } from 'vue-router'
import { decideRoute } from '../lib/accessRoute.js'
import { chatEnabled, loadChatEnabled, setChatLive, setChatPage } from '../lib/chat.js'
import { openChatWide } from '../lib/chatPanel.js'
import { authReady, confirmed, hinted, isWaiting, loadProfile, profile, session } from '../lib/auth.js'
import AdminReportsView from '../views/AdminReportsView.vue'
import AdminLogView from '../views/AdminLogView.vue'
import AdminClassView from '../views/AdminClassView.vue'
import AdminContentView from '../views/AdminContentView.vue'
import AdminPeopleView from '../views/AdminPeopleView.vue'
import AdminView from '../views/AdminView.vue'
import HomeView from '../views/HomeView.vue'
import LiveNoteView from '../views/LiveNoteView.vue'
import LoginView from '../views/LoginView.vue'
import NodeView from '../views/NodeView.vue'
import NotesView from '../views/NotesView.vue'
import NoteWriteView from '../views/NoteWriteView.vue'
import RegisterView from '../views/RegisterView.vue'
import ScheduleView from '../views/ScheduleView.vue'
import SettingsView from '../views/SettingsView.vue'
import WaitingView from '../views/WaitingView.vue'

// After signing in, ask the backend for the profile: a 404 sends the user to
// Register, anything else to the home.
const routes = [
  { path: '/', name: 'home', component: HomeView, meta: { layout: 'app' } },
  { path: '/notifications', name: 'notifications', component: () => import('../views/NotificationsView.vue'), meta: { layout: 'app' } },
  { path: '/oauth/consent', name: 'oauth-consent', component: () => import('../views/OAuthConsentView.vue') },
  { path: '/login', name: 'login', component: LoginView, meta: { public: true } },
  { path: '/register', name: 'register', component: RegisterView, meta: { public: true } },
  // Signed in but not let in (pending or blocked): the only screen such a person gets. It needs a
  // session, so it is not public, and it has no sidebar.
  { path: '/waiting', name: 'waiting', component: WaitingView },
  { path: '/welcome', name: 'welcome', component: () => import('../views/WelcomeView.vue'), meta: { layout: 'app' } },
  { path: '/notes', name: 'notes', component: NotesView, meta: { layout: 'app' } },
  // Writing one: a new note (`new`), or one of yours until the daily pass takes it. One route,
  // kept as one page (`meta.page`), so a new note taking its id in the URL doesn't reload it.
  {
    path: '/notes/:id(\\d+|new)',
    name: 'note',
    component: NoteWriteView,
    meta: { layout: 'app', page: 'note' },
  },
  // One screen for a section and one for a page: the node says which.
  { path: '/node/:id', name: 'node', component: NodeView, meta: { layout: 'app' } },
  // Not a page: opens the same chat as the bubble, wide (lib/chatPanel.js). Only where the
  // admin turned the chat on.
  {
    path: '/chat',
    name: 'chat',
    component: { render: () => null },
    meta: { layout: 'app', chat: true },
    // Not a page: it opens the chat wide over wherever you are (or over home, when it is the
    // first thing you open) and goes nowhere.
    beforeEnter: (to, from) => {
      openChatWide()
      return from.matched.length ? false : { name: 'home' }
    },
  },
  // A live note, watched read-only; its author is sent back to the note they are writing.
  { path: '/live/:id(\\d+)', name: 'live-note', component: LiveNoteView, meta: { layout: 'app' } },
  { path: '/schedule', name: 'schedule', component: ScheduleView, meta: { layout: 'app' } },
  // Routes: guided courses. The reader is a full-screen view of its own (it folds the shell).
  { path: '/routes', name: 'routes', component: () => import('../views/RoutesHomeView.vue'), meta: { layout: 'app' } },
  // Explore: a session of its own, kept as one page (`meta.page`) so starting a session and
  // taking its id in the URL doesn't remount the screen or drop its stream.
  { path: '/explore', name: 'explore', component: () => import('../views/ExploreView.vue'), meta: { layout: 'app', page: 'explore' } },
  {
    path: '/explore/:sessionId',
    name: 'explore-session',
    component: () => import('../views/ExploreView.vue'),
    meta: { layout: 'app', page: 'explore' },
  },
  { path: '/routes/new', name: 'route-new', component: () => import('../views/RouteNewView.vue'), meta: { layout: 'app' } },
  { path: '/routes/:id(\\d+)', name: 'route-index', component: () => import('../views/RouteIndexView.vue'), meta: { layout: 'app' } },
  { path: '/routes/:id(\\d+)/leaderboard', name: 'route-leaderboard', component: () => import('../views/RouteLeaderboardView.vue'), meta: { layout: 'app' } },
  { path: '/routes/:id(\\d+)/pages/:pageId(\\d+)', name: 'route-page', component: () => import('../views/RoutePageView.vue'), meta: { layout: 'app', page: 'route-page' } },
  { path: '/settings', name: 'settings', component: SettingsView, meta: { layout: 'app' } },
  // The admin panel is three pages under one shell (title and selector): /admin itself is the
  // content, so old links and `{ name: 'admin' }` keep working. `meta.page` keeps the shell
  // still while the pages inside it change.
  {
    path: '/admin',
    component: AdminView,
    meta: { layout: 'app', admin: true, page: 'admin' },
    children: [
      { path: '', name: 'admin', redirect: { name: 'admin-content' } },
      { path: 'content', name: 'admin-content', component: AdminContentView },
      { path: 'people', name: 'admin-people', component: AdminPeopleView },
      { path: 'class', name: 'admin-class', component: AdminClassView },
      { path: 'reports', name: 'admin-reports', component: AdminReportsView },
    ],
  },
  {
    path: '/admin/log',
    name: 'admin-log',
    component: AdminLogView,
    meta: { layout: 'app', admin: true },
  },
  // Development only: the sample pages of the web agent, drawn with the real renderer.
  ...(import.meta.env.DEV
    ? [
        {
          path: '/dev/route/:course?/:page?',
          name: 'dev-route',
          component: () => import('../views/DevRouteView.vue'),
          meta: { public: true },
        },
        {
          path: '/dev/pages',
          name: 'dev-pages',
          component: () => import('../views/DevPagesView.vue'),
          meta: { public: true },
        },
        {
          path: '/dev/live',
          name: 'dev-live',
          component: () => import('../views/DevLiveView.vue'),
          meta: { public: true },
        },
        {
          path: '/dev/study',
          name: 'dev-study',
          component: () => import('../views/DevStudyView.vue'),
          meta: { public: true },
        },
        {
          path: '/dev/actions',
          name: 'dev-actions',
          component: () => import('../views/DevActionsView.vue'),
          meta: { public: true },
        },
        {
          path: '/dev/pass-alert',
          name: 'dev-pass-alert',
          component: () => import('../views/DevPassAlertView.vue'),
          meta: { public: true },
        },
        {
          path: '/dev/note-ai',
          name: 'dev-note-ai',
          component: () => import('../views/DevNoteAiView.vue'),
          meta: { public: true },
        },
        {
          path: '/dev/curio',
          name: 'dev-curio',
          component: () => import('../views/DevCurioView.vue'),
          meta: { public: true },
        },
        {
          path: '/dev/explore',
          name: 'dev-explore',
          component: () => import('../views/DevExploreView.vue'),
          meta: { public: true },
        },
      ]
    : []),
  { path: '/:pathMatch(.*)*', redirect: { name: 'home' } },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

// Where a visit goes for the person we know about: `true` to let it through, or a redirect.
function decide(to, current) {
  return decideRoute(to, current, Boolean(session.value))
}

router.beforeEach(async (to) => {
  // With a snapshot of the last confirmed profile (lib/auth.js) the visit goes through at once
  // and is checked again when the server answers (below). The chat route waits: it needs the
  // admin's setting, which only a confirmed session can read.
  if (!hinted.value || to.meta.chat) {
    // Wait for the initial Supabase session before deciding.
    await authReady
    await confirmed
  }

  if (!hinted.value && !session.value) return decide(to, null)

  let current = profile.value
  if (!hinted.value) {
    try {
      current = await loadProfile()
    } catch {
      current = null
    }
  }

  const verdict = decide(to, current)
  if (verdict !== true) return verdict
  if (to.meta.chat) {
    if (chatEnabled.value === null) await loadChatEnabled()
    if (!chatEnabled.value) return { name: 'home' }
  }
  return true
})

// The server's answer can disagree with the snapshot a visit went through on: blocked, waiting,
// no longer an admin, signed out. The page we are on is judged again with what is now known.
confirmed.then(() => {
  const here = router.currentRoute.value
  if (!here.matched.length) return
  const verdict = decide(here, profile.value)
  if (verdict !== true) router.replace(verdict)
})

router.afterEach((to) => {
  if (to.name === 'node') setChatPage(Number(to.params.id))
  else if (to.name !== 'note') setChatPage(null)
  setChatLive(to.name === 'live-note' ? Number(to.params.id) : null)
})

export default router
