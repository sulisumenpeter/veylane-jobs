import {career} from './career-config.js'

const root = document.getElementById('career-services')
const find = selector => root.querySelector(selector)
const element = (tag, text, cls) => {
  const node = document.createElement(tag)
  if (text) node.textContent = text
  if (cls) node.className = cls
  return node
}

function link(label, href, title, external = false) {
  const a = element('a', label)
  a.href = href
  a.setAttribute('aria-label', label + ' — ' + title)
  if (external) {
    a.target = '_blank'
    a.rel = 'noopener noreferrer'
  }
  return a
}

function https(value) {
  try { return new URL(value).protocol === 'https:' } catch { return false }
}

function contacts(title, resource = false) {
  const group = element('div', '', 'cs-links')
  const request = resource
    ? 'Please send me details about ' + title + ', including availability, cost and how to get access.'
    : 'I’m interested in ' + title + '. Please share pricing, availability and what’s included.'
  const body = encodeURIComponent('Hello Peter,\n\n' + request + '\n\nMy goal: ' +
    (resource ? '' : '\nPreferred dates and times: \nTime zone: ') + '\nName: ')
  const subject = encodeURIComponent('Veylane Jobs — ' + title)
  group.append(
    link('WhatsApp', 'https://wa.me/' + career.whatsapp + '?text=' + body, title, true),
    link('Email', 'mailto:' + career.email + '?subject=' + subject + '&body=' + body, title)
  )
  return group
}

function addActions(card, offer, resource = false) {
  const title = card.querySelector('h3').textContent
  if (offer.price) card.append(element('b', offer.price, 'cs-price'))
  if (resource && offer.guide) {
    card.append(link('Read free guides', '#guides', title))
    return
  }
  if (resource && https(offer.purchaseUrl)) {
    card.append(link('Buy now', offer.purchaseUrl, title, true))
    return
  }
  const details = element('details')
  const cta = resource ? 'Ask about access' : offer.price ? 'Enquire now' : 'Enquire about pricing'
  const summary = element('summary', cta)
  summary.setAttribute('aria-label', cta + ' — ' + title)
  details.append(summary, contacts(title, resource))
  card.append(details)
  if (https(offer.bookingUrl)) card.append(link('Book a session', offer.bookingUrl, title, true))
  if (https(offer.paymentUrl)) card.append(link('Pay securely', offer.paymentUrl, title, true))
}

for (const card of root.querySelectorAll('[data-service]')) {
  addActions(card, career.services[card.dataset.service] || {})
}

for (const item of career.resources) {
  const card = element('li')
  card.append(element('h3', item.title), element('p', item.text))
  addActions(card, item, true)
  find('.cs-resources').append(card)
  find('.cs-learn').hidden = false
}

const adviser = career.adviser
if (adviser.headshot) {
  const portrait = element("img", "", "cs-headshot")
  portrait.alt = adviser.name
  portrait.width = portrait.height = 108
  portrait.loading = "lazy"
  portrait.src = adviser.headshot
  find(".cs-adviser").prepend(portrait)
}
find('#cs-name').textContent = adviser.name
find('.cs-bio').append(element('p', adviser.intro))
for (const [label, value] of [['Experience', adviser.experience], ['Qualifications', adviser.qualifications]]) {
  if (value) find('.cs-bio').append(element('h3', label), element('p', value))
}
find('.cs-contact').append(contacts(find('[data-service="consultation"] h3').textContent))
const booking = career.services.consultation.bookingUrl
if (https(booking)) find('.cs-contact').append(link('Book a session', booking, adviser.name, true))
find('.cs-adviser').hidden = false

for (const {quote, attribution} of career.testimonials) {
  if (!quote || !attribution) continue
  const figure = element('figure')
  figure.append(element('blockquote', quote), element('figcaption', attribution))
  find('.cs-quotes').append(figure)
  find('.cs-quotes').hidden = false
}
