// Settings for the homepage career section only. Use public HTTPS links.
// Each offer can have a price including currency, bookingUrl and paymentUrl.
// Leave values blank to use enquiries. No payment is collected on this site.
export const career = {
  email: 'sulisumenpeter.tech@gmail.com',
  whatsapp: '2347032779814', // Country code and number, digits only
  adviser: {
    name: 'Sulisumen Peter',
    headshot: 'sulisumen-peter.jpg',
    intro: 'Peter offers one-on-one support for your job search. Share a role you’re considering or a challenge you’ve run into, and ask Peter which service would suit your goal.',
    experience: '',
    qualifications: ''
  },
  services: {
    consultation: {price: '', bookingUrl: '', paymentUrl: ''},
    assessment: {},
    cv: {},
    linkedin: {},
    interview: {},
    transition: {},
    skills: {},
    remote: {},
    training: {},
    mentorship: {}
  },
  // A purchase URL goes directly to the provider. Only list approved resources.
  resources: [
    {title: 'E-books', text: 'Ask about self-paced reading for your target career.', price: '', purchaseUrl: ''},
    {title: 'Online courses', text: 'Find out which courses match your skills and schedule.'},
    {title: 'Career guides', text: 'Read practical advice on applications, portfolios and sponsorship.', guide: true},
    {title: 'Training programmes', text: 'Ask about upcoming training, entry requirements and dates.'}
  ],
  // Add only approved, genuine entries in the form {quote: '...', attribution: '...'}.
  testimonials: []
}
