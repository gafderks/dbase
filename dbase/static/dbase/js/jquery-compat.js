/**
 * Restores the functions that jQuery 4 removed but corejs-typeahead still uses.
 * Needs to be imported before corejs-typeahead.
 */
import $ from 'jquery';

$.isArray = Array.isArray;
$.isFunction = value => typeof value === 'function';
$.parseJSON = JSON.parse;
