import {
  Archive, Bell, BookOpen, Box, Check, Cloud, Code, FileCode2, Flag, FolderKanban, FolderTree, Hammer,
  HardDrive, HardDriveDownload, Languages, Link2, List, Mail, Package, PencilRuler, Play, Plug, Search,
  Shapes, SquarePen, SquareTerminal, Stethoscope, Smartphone, Wrench, Zap, FileCheck, FlaskConical, Eraser, CircleHelp,
} from '@lucide/vue'
import { ChromeLogo, JavaLogo, MavenLogo, SpringBootLogo, SpringLogo } from '../logos.js'

// The icons and logos the java-maven lessons' data names. A lesson's data says «shapes» or «maven»;
// this is where the name becomes a component.
export const ICONS = {
  archive: Archive, bell: Bell, 'book-open': BookOpen, box: Box, check: Check, cloud: Cloud, code: Code,
  'circle-help': CircleHelp, 'file-check': FileCheck, 'file-code-2': FileCode2, flag: Flag,
  'flask-conical': FlaskConical, eraser: Eraser, 'folder-kanban': FolderKanban, 'folder-tree': FolderTree,
  hammer: Hammer, 'hard-drive': HardDrive, 'hard-drive-download': HardDriveDownload, languages: Languages,
  'link-2': Link2, list: List, mail: Mail, package: Package, 'pencil-ruler': PencilRuler, play: Play,
  plug: Plug, search: Search, shapes: Shapes, smartphone: Smartphone, 'square-pen': SquarePen,
  'square-terminal': SquareTerminal, stethoscope: Stethoscope, wrench: Wrench, zap: Zap,
  'logo-chrome': ChromeLogo, 'logo-java': JavaLogo, 'logo-maven': MavenLogo, 'logo-spring': SpringLogo,
  'logo-spring-boot': SpringBootLogo,
}
export const icon = (name) => ICONS[name] || null
// The same, for exercises whose items carry an `icon` name.
export const withIcons = (items) => (items || []).map((i) => (i.icon ? { ...i, icon: icon(i.icon) } : i))
